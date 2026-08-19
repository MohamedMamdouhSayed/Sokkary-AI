export default function DashboardSkeleton({ rows = 3 }) {
  return (
    <div className="max-w-5xl mx-auto px-5 py-8 animate-pulse">
      <div className="h-8 bg-brand-light rounded-lg w-64 mb-2" />
      <div className="h-4 bg-brand-light rounded w-96 mb-8" />
      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        {Array.from({ length: 4 }).map((_, i) => (
          <div key={i} className="h-24 bg-white rounded-xl border border-brand-light" />
        ))}
      </div>
      <div className="grid lg:grid-cols-2 gap-4">
        {Array.from({ length: rows }).map((_, i) => (
          <div key={i} className="h-40 bg-white rounded-xl border border-brand-light" />
        ))}
      </div>
    </div>
  );
}
