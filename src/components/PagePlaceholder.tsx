export function PagePlaceholder({ title, description }: { title: string; description: string }) {
  return (
    <div className="bg-white rounded-lg border border-slate-200 p-6">
      <h1 className="text-xl font-semibold text-slate-900">{title}</h1>
      <p className="mt-2 text-slate-600 max-w-2xl">{description}</p>
      <div className="mt-6 rounded border border-dashed border-slate-300 p-6 text-sm text-slate-500 bg-slate-50">
        Module foundation is in place. Functional implementation is scheduled in the planned phase.
      </div>
    </div>
  );
}
