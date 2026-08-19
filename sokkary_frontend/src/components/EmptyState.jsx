export default function EmptyState({ icon = "📭", title, body }) {
  return (
    <div className="bg-white rounded-xl border border-brand-light p-8 text-center">
      <span className="text-3xl block mb-3" aria-hidden="true">{icon}</span>
      <p className="font-display font-semibold text-brand-darkest">{title}</p>
      {body && <p className="font-body text-sm text-slate-500 mt-2">{body}</p>}
    </div>
  );
}
