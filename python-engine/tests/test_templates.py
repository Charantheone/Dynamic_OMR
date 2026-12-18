from fastapi.testclient import TestClient
from app.main import app
import json
import uuid


def auth_headers(client: TestClient):
    r = client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    assert r.status_code == 200
    token = r.json()["access_token"]
    return {"X-Session-Token": token}


def test_template_create_and_versioning():
    with TestClient(app) as client:
        headers = auth_headers(client)
        exam = client.post("/api/exams", headers=headers, json={
            "name": "Template Exam", "code": f"TPL-{uuid.uuid4().hex[:6].upper()}", "total_marks": 100, "total_questions": 50
        }).json()

        tpl = client.post("/api/templates", headers=headers, json={
            "exam_id": exam["id"], "name": "A4 50Q", "description": "test",
            "version": {"total_questions": 40, "options_per_question": 4, "columns_count": 2, "bubble_radius_mm": 3.0}
        })
        assert tpl.status_code == 201
        tpl_id = tpl.json()["id"]

        versions = client.get(f"/api/templates/{tpl_id}/versions", headers=headers)
        assert versions.status_code == 200
        v1 = versions.json()[0]
        assert v1["version_number"] == 1
        assert v1["is_locked"] is False

        v2 = client.post(f"/api/templates/{tpl_id}/versions", headers=headers, json={
            "total_questions": 40, "options_per_question": 4, "columns_count": 2, "bubble_radius_mm": 3.0
        })
        assert v2.status_code == 201
        assert v2.json()["version_number"] == 2

        pub = client.post(f"/api/templates/versions/{v1['id']}/publish", headers=headers)
        assert pub.status_code == 200
        assert pub.json()["is_locked"] is True


def test_reference_template_version_creation():
    with TestClient(app) as client:
        headers = auth_headers(client)
        exam = client.post("/api/exams", headers=headers, json={
            "name": "Reference Template Exam", "code": f"REF-{uuid.uuid4().hex[:6].upper()}", "total_marks": 100, "total_questions": 100
        }).json()
        payload = {
            "total_questions": 100, "options_per_question": 4, "columns_count": 2,
            "bubble_radius_mm": 3.0, "page_size": "A4", "orientation": "portrait",
            "layout_mode": "reference", "questions_per_page": 100,
            "layout_json": {"layout_mode": "reference", "questions_per_page": 100},
        }
        res = client.post("/api/templates/validate-layout", headers=headers, json=payload)
        assert res.status_code == 200, res.text
        data = res.json()
        assert data["layout_mode"] == "reference"
        assert data["layout"]["config"]["columns_count"] == 4
        assert data["layout"]["config"]["options_per_question"] == 4
        assert data["layout"]["config"]["bubble_radius_mm"] == 2.7165
        assert data["layout"]["config"]["questions_per_page"] == 50
        assert len(data["layout"]["pages"]) == 2
        assert all("A" in p["option_label"] or "B" in p["option_label"] or "C" in p["option_label"] or "D" in p["option_label"] for p in data["layout"]["positions"])

        created = client.post("/api/templates", headers=headers, json={
            "exam_id": exam["id"], "name": "Reference 100Q", "description": "reference geometry", "version": payload,
        })
        assert created.status_code == 201, created.text
        versions = client.get(f"/api/templates/{created.json()['id']}/versions", headers=headers).json()
        assert versions[0]["columns_count"] == 4
        assert round(versions[0]["bubble_radius_mm"], 4) == 2.7165
        stored = json.loads(versions[0]["layout_json"])
        assert stored["layout_mode"] == "reference"
        assert stored["option_labels_inside_bubbles"] is True
        assert len(stored["positions"]) == 400


def test_rightmost_bubble_clearance_matrix():
    with TestClient(app) as client:
        headers = auth_headers(client)
        configs = [
            (50, 4, 2, 3.0, "standard"),
            (100, 4, 4, 3.0, "standard"),
            (100, 5, 4, 2.5, "compact"),
            (150, 4, 4, 2.5, "compact"),
            (200, 4, 4, 2.5, "compact"),
        ]
        for q, o, cols, radius, mode in configs:
            payload = {"total_questions": q, "options_per_question": o, "columns_count": cols,
                       "bubble_radius_mm": radius, "page_size": "A4", "orientation": "portrait",
                       "layout_mode": mode, "layout_json": {"layout_mode": mode}}
            if q in (150, 200):
                payload["layout_json"]["questions_per_page"] = 100
            res = client.post("/api/templates/validate-layout", json=payload, headers=headers)
            assert res.status_code == 200, (q, o, cols, res.text)
            data = res.json()
            assert data["metrics"]["fits"] is True
            layout = data["layout"]
            assert layout["page"]["width_mm"] == 210 and layout["page"]["height_mm"] == 297
            assert len(layout["positions"]) == q * o
            assert min(int(p["question"]) for p in layout["positions"]) == 1
            assert max(int(p["question"]) for p in layout["positions"]) == q
            assert sorted({int(p["option_index"]) for p in layout["positions"]}) == list(range(o))
            page_right = layout["page"]["width_mm"] - layout["margins_mm"]["margin_right_mm"]
            col_gap = layout["config"]["column_gap_mm"]
            left = layout["margins_mm"]["margin_left_mm"]
            col_w = (page_right - left - col_gap * (cols - 1)) / cols
            for pos in layout["positions"]:
                assert pos["x_mm"] + pos["r_mm"] <= page_right + 0.01
                assert pos["x_mm"] - pos["r_mm"] >= left - 0.01
            for pnum in sorted({int(p["page"]) for p in layout["positions"]}):
                positions = [p for p in layout["positions"] if int(p["page"]) == pnum]
                q_start = min(int(p["question"]) for p in positions)
                rows_per_col = layout["config"]["rows_per_col"]
                for col in range(cols):
                    col_positions = [p for p in positions if ((int(p["question"]) - q_start) // rows_per_col) == col]
                    if not col_positions:
                        continue
                    last = max(col_positions, key=lambda x: (int(x["question"]), int(x["option_index"])))
                    col_right = left + col * (col_w + col_gap) + col_w
                    line_half = layout["border_line_width_mm"] / 2
                    clearance = col_right - (float(last["x_mm"]) + float(last["r_mm"])) - line_half
                    assert clearance >= 2.0 - 0.01, (q, o, cols, pnum, col, clearance)



def test_dense_layouts_no_zone_collisions_and_page_fit():
    with TestClient(app) as client:
        headers = auth_headers(client)
        cases = [
            (100,4,4,3.0,"standard",100),
            (150,4,4,1.8,"ultra_compact",150),
            (160,4,4,1.8,"ultra_compact",160),
            (200,4,4,1.8,"ultra_compact",200),
            (200,5,4,1.8,"ultra_compact",200),
            (100,6,4,2.0,"ultra_compact",100),
        ]
        for q,o,cols,radius,mode,qpp in cases:
            payload = {"total_questions":q,"options_per_question":o,"columns_count":cols,
                       "bubble_radius_mm":radius,"page_size":"A4","orientation":"portrait",
                       "layout_mode":mode,"layout_json":{"layout_mode":mode,"questions_per_page":qpp}}
            res = client.post("/api/templates/validate-layout", json=payload, headers=headers)
            assert res.status_code == 200, (q,o,cols,res.text)
            data = res.json()
            metrics = data["metrics"]
            layout = data["layout"]
            assert metrics["fits"] is True, (q,o,cols,metrics)
            assert metrics["pages"] == 1, (q,o,cols,metrics)
            assert metrics["right_edge_clearance_mm"] >= 2.0 - 0.01
            assert layout.get("collisions", []) == [], (q,o,cols,layout.get("collisions"))
            zones = layout["zones_mm"]
            positions = layout["positions"]
            top = max(float(p["y_mm"]) + float(p["r_mm"]) for p in positions)
            bot = min(float(p["y_mm"]) - float(p["r_mm"]) for p in positions)
            # no overlap into instruction/footer zones
            assert top <= zones["question_grid"]["top"] + 0.01, (q, top, zones["question_grid"]["top"])
            assert bot >= zones["question_grid"]["bottom"] - 0.01, (q, bot, zones["question_grid"]["bottom"])
            assert zones["instructions"]["bottom"] <= zones["question_grid"]["top"] + 0.01
            assert zones["footer"]["top"] >= 0
            # no printed QR
            assert "qr" not in layout
            assert "qr" not in zones
            # all bubbles inside printable area
            left = zones["question_grid"]["left"]
            right = zones["question_grid"]["right"]
            for p in positions:
                assert float(p["x_mm"]) - float(p["r_mm"]) >= left - 0.01
                assert float(p["x_mm"]) + float(p["r_mm"]) <= right + 0.01


def test_all_question_counts_20_to_200_dynamic_geometry():
    from app.services.template_geometry import compute_layout
    # Every integer question count 20..200 must pass. Test representative column/option combos per count.
    for q in range(20, 201):
        combos = [(4,4,2.0,"ultra_compact")]
        if q % 10 == 0:
            combos += [(2,4,2.5,"standard"), (3,4,2.2,"compact"), (4,5,1.8,"ultra_compact")]
        if q in (20,50,100,150,160,200):
            combos += [(2,2,3.0,"standard"), (3,3,2.2,"compact"), (4,2,2.0,"ultra_compact")]
        for cols, options, radius, mode in combos:
            layout = compute_layout({"total_questions":q,"options_per_question":options,"columns_count":cols,
                               "bubble_radius_mm":radius,"page_size":"A4","orientation":"portrait",
                               "layout_mode":mode,"layout_json":{"layout_mode":mode,"questions_per_page":q}}, allow_multi_page=True)
            metrics = layout["metrics"]
            positions = layout["positions"]
            assert layout.get("collisions", []) == [], (q, cols, options, layout.get("collisions"))
            assert metrics["fits"] is True
            seen = set()
            for p in positions:
                key = (int(p["page"]), int(p["question"]), int(p["option_index"]))
                assert key not in seen
                seen.add(key)
            expected = 0
            for page in layout["pages"]:
                count_q = int(page["question_end"]) - int(page["question_start"]) + 1
                expected += count_q * options
            assert len(positions) == expected
            qs = sorted({int(p["question"]) for p in positions})
            assert qs == list(range(1, q+1))
            for qq in qs:
                opts = sorted(int(p["option_index"]) for p in positions if int(p["question"]) == qq)
                assert opts == list(range(options))
            zones = layout["zones_mm"]
            top = max(float(p["y_mm"]) + float(p["r_mm"]) for p in positions)
            bot = min(float(p["y_mm"]) - float(p["r_mm"]) for p in positions)
            assert top <= zones["question_grid"]["top"] + 0.01
            assert bot >= zones["question_grid"]["bottom"] - 0.01
            assert zones["instructions"]["bottom"] <= zones["question_grid"]["top"] + 0.01
            assert "qr" not in layout
            assert "qr" not in zones
            left = zones["question_grid"]["left"]; right = zones["question_grid"]["right"]
            for p in positions:
                assert float(p["x_mm"]) - float(p["r_mm"]) >= left - 0.01
                assert float(p["x_mm"]) + float(p["r_mm"]) <= right + 0.01
            # no duplicate/missing across pages
            all_q = [int(p["question"]) for p in positions if int(p["option_index"]) == 0]
            assert sorted(all_q) == list(range(1, q+1))

def test_layout_right_edge_clearance_for_100q_4col():
    with TestClient(app) as client:
        headers = auth_headers(client)
        payload = {"total_questions":100,"options_per_question":4,"columns_count":4,"bubble_radius_mm":3.0,"page_size":"A4","orientation":"portrait","layout_mode":"standard","layout_json":{"layout_mode":"standard"}}
        res = client.post("/api/templates/validate-layout", json=payload, headers=headers)
        assert res.status_code == 200
        data = res.json()
        metrics = data["metrics"]
        layout = data["layout"]
        assert metrics["fits"] is True
        assert metrics["right_edge_clearance_mm"] >= 2.0
        cols = layout["config"]["columns_count"]
        rows_per_col = layout["config"]["rows_per_col"]
        col_gap = layout["config"]["column_gap_mm"]
        left = layout["margins_mm"]["margin_left_mm"]
        right = 210.0 - layout["margins_mm"]["margin_right_mm"]
        col_w = (right-left - col_gap*(cols-1))/cols
        by_page = {}
        for p in layout["positions"]:
            by_page.setdefault(p["page"], []).append(p)
        for page, positions in by_page.items():
            q_start = min(int(pp["question"]) for pp in positions)
            for col in range(cols):
                col_positions = [p for p in positions if ((int(p["question"]) - q_start) // rows_per_col) == col]
                if not col_positions:
                    continue
                last = max(col_positions, key=lambda x: (int(x["question"]), int(x["option_index"])))
                col_left = left + col*(col_w + col_gap)
                col_right = col_left + col_w
                clearance = col_right - (float(last["x_mm"]) + float(last["r_mm"]))
                assert clearance >= 1.9, (page, col, last["question"], clearance)
                assert float(last["x_mm"]) + float(last["r_mm"]) <= right + 0.01


def test_instruction_text_and_footer_are_aligned_without_overlap(tmp_path):
    import json
    import pymupdf
    from app.services.omr_pdf import build_sheet_pdf
    from app.services.template_geometry import compute_layout

    layout = compute_layout({
        "total_questions": 20,
        "options_per_question": 4,
        "columns_count": 4,
        "bubble_radius_mm": 3.0,
        "layout_mode": "standard",
        "layout_json": {"layout_mode": "standard", "questions_per_page": 20},
    }, allow_multi_page=False)
    version = {
        "version_number": 1,
        "total_questions": 20,
        "options_per_question": 4,
        "columns_count": 4,
        "bubble_radius_mm": 3.0,
        "layout_json": json.dumps(layout),
    }
    pdf_path = tmp_path / "alignment.pdf"
    build_sheet_pdf(
        out_path=pdf_path,
        exam={"name": "Test", "code": "T", "academic_year": "2026", "exam_date": "2026-01-01"},
        student={"name": "Student", "hall_ticket_number": "HT1", "registration_number": "REG1", "class_name": "C", "group_name": "G", "institution_name": "College"},
        template_version=version,
        sheet_code="CAL-B5E1541DFAE0",
        calibration=True,
    )
    page = pymupdf.open(pdf_path)[0]
    text = page.get_text()
    expected_instruction = "Use blue/black ball pen. Fill bubbles completely. Do not tick/cross."
    assert expected_instruction in text
    assert "Erase cleanly if changed." not in text
    assert "Sheet ID: CAL-B5E1541DFAE0  Calibration" in text
    assert "Ver:" not in text and "p1/1" not in text
    assert "Do not fold or damage registration marks" in text
    assert len(page.get_images(full=True)) == 0

    spans = []
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            for span in line["spans"]:
                value = span["text"].strip()
                if value in {"College", "Instructions:", expected_instruction} or value.startswith("Sheet ID:"):
                    spans.append((value, span["bbox"]))
    bbox = {value: box for value, box in spans}
    assert bbox["College"][3] < bbox["Instructions:"][1]
    assert bbox[expected_instruction][0] > bbox["Instructions:"][2]

    margins = layout["margins_mm"]
    reg_size = layout["registration_mark_size_mm"]
    assert layout["footer_left_x_mm"] >= margins["margin_left_mm"] + reg_size + 1.9
    assert layout["footer_right_x_mm"] <= 210 - margins["margin_right_mm"] - reg_size - 1.9
    assert margins["margin_bottom_mm"] + reg_size / 2 <= layout["footer_text_y_mm"] <= margins["margin_bottom_mm"] + reg_size + 1


def test_reference_layout_matches_sample_geometry_for_all_counts():
    from app.services.template_geometry import compute_layout

    first = None
    for q in range(20, 201):
        layout = compute_layout({
            "total_questions": q,
            "options_per_question": 4,
            "columns_count": 4,
            "bubble_radius_mm": 2.5,
            "layout_mode": "reference",
        })
        assert layout["layout_mode"] == "reference"
        assert layout["collisions"] == []
        assert layout["metrics"]["fits"] is True
        assert layout["metrics"]["pages"] == (q + 49) // 50
        assert len(layout["pages"]) == layout["metrics"]["pages"]
        assert layout["option_labels_inside_bubbles"] is True
        assert layout["print_qr"] is False
        assert len(layout["positions"]) == q * 4
        assert sorted({int(p["question"]) for p in layout["positions"]}) == list(range(1, q + 1))
        for page in layout["pages"]:
            page_positions = [p for p in layout["positions"] if int(p["page"]) == page["page_number"]]
            assert len(page_positions) == (page["question_end"] - page["question_start"] + 1) * 4
            assert min(int(p["question"]) for p in page_positions) == page["question_start"]
            assert max(int(p["question"]) for p in page_positions) == page["question_end"]

        ref = layout["reference"]
        assert ref["sample"]["file"] == "sample/50.JPG"
        assert ref["rows_per_column"] == [13, 13, 13, 11]
        assert len(ref["row_centers_mm"]) == 13
        assert len(ref["panels_mm"]) == 4
        assert [p["rows"] for p in ref["panels_mm"]] == [13, 13, 13, 11]
        assert round(ref["grid_mm"]["height"], 3) == 148.5
        assert round(ref["grid_mm"]["width"], 3) == 176.027
        assert round(ref["bubble_radius_mm"], 4) == 2.7165
        assert round(ref["row_pitch_mm"], 4) == 11.228
        assert round(ref["option_pitch_mm"], 4) == 7.7872
        for option_x in ref["option_offsets_mm"]:
            assert option_x >= ref["bubble_radius_mm"]

        for p in layout["positions"]:
            assert float(p["r_mm"]) == ref["bubble_radius_mm"]
            panel_index = 0
            if int(p["question"]) - layout["pages"][int(p["page"]) - 1]["question_start"] >= 26:
                panel_index = 2 if int(p["question"]) - layout["pages"][int(p["page"]) - 1]["question_start"] < 39 else 3
            elif int(p["question"]) - layout["pages"][int(p["page"]) - 1]["question_start"] >= 13:
                panel_index = 1
            panel = ref["panels_mm"][panel_index]
            assert float(p["x_mm"]) - float(p["r_mm"]) >= panel["left"] - 0.01
            assert float(p["x_mm"]) + float(p["r_mm"]) <= panel["right"] + 0.01
            zone = layout["zones_mm"]["reference_grid"]
            assert float(p["y_mm"]) - float(p["r_mm"]) >= zone["bottom"] - 0.01
            assert float(p["y_mm"]) + float(p["r_mm"]) <= zone["top"] + 0.01

        signature = {
            "panels": ref["panels_mm"],
            "rows": ref["row_centers_mm"],
            "offsets": ref["option_offsets_mm"],
            "margins": layout["margins_mm"],
        }
        if first is None:
            first = signature
        else:
            assert signature == first


def test_reference_pdf_counts_render_and_keep_option_labels_inside_bubbles(tmp_path):
    import json as json_module
    import pymupdf
    from app.services.omr_pdf import build_sheet_pdf
    from app.services.template_geometry import compute_layout

    counts = [20, 30, 40, 50, 60, 100, 150, 160, 200]
    for q in counts:
        layout = compute_layout({
            "total_questions": q,
            "options_per_question": 4,
            "columns_count": 4,
            "bubble_radius_mm": 2.5,
            "layout_mode": "reference",
        })
        version = {
            "version_number": 1,
            "total_questions": q,
            "options_per_question": 4,
            "columns_count": 4,
            "bubble_radius_mm": 2.7165,
            "layout_json": json_module.dumps(layout),
        }
        pdf_path = tmp_path / f"reference_{q}.pdf"
        result = build_sheet_pdf(
            out_path=pdf_path,
            exam={"name": "Reference Exam", "code": "REF", "academic_year": "2026", "exam_date": "2026-01-01"},
            student={"name": "Student", "hall_ticket_number": "HT1", "registration_number": "REG1", "class_name": "C", "group_name": "G", "institution_name": "College"},
            template_version=version,
            sheet_code=f"REF{q}",
        )
        assert result["pages_count"] == (q + 49) // 50
        doc = pymupdf.open(pdf_path)
        assert doc.page_count == result["pages_count"]
        for page in doc:
            text = page.get_text()
            assert "Ver:" not in text
            assert "p1/" not in text and "p2/" not in text and "p3/" not in text and "p4/" not in text
            assert "Do not fold or damage registration marks" in text
            assert len(page.get_images(full=True)) == 0
            pix = page.get_pixmap(matrix=pymupdf.Matrix(1, 1), alpha=False)
            assert pix.width > 0 and pix.height > 0
        doc.close()

    sample = pymupdf.open(tmp_path / "reference_50.pdf")[0]
    spans = [s for b in sample.get_text("dict")["blocks"] for line in b.get("lines", []) for s in line["spans"]]
    option_spans = [s for s in spans if s["text"] in ("A", "B", "C", "D")]
    assert len(option_spans) >= 200
    for p in layout["positions"]:
        if int(p["page"]) != 1:
            continue
        cx = float(p["x_mm"]) * 72 / 25.4
        cy = (297.0 - float(p["y_mm"])) * 72 / 25.4
        hits = [s for s in option_spans if abs((s["bbox"][0] + s["bbox"][2]) / 2 - cx) < 3 and abs((s["bbox"][1] + s["bbox"][3]) / 2 - cy) < 3]
        assert hits, (p["question"], p["option_label"], cx, cy)
