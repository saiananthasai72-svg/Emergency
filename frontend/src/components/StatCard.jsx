export function StatCard({ title, value, subtitle, icon: Icon, accent = "blue", onClick }) {
  const accents = {
    red: "from-red-500/20 to-red-900/10 border-red-500/30 text-red-400",
    orange: "from-orange-500/20 to-orange-900/10 border-orange-500/30 text-orange-400",
    blue: "from-sky-500/20 to-navy-800/40 border-sky-400/30 text-sky-400",
    emerald: "from-emerald-500/20 to-emerald-900/10 border-emerald-500/30 text-emerald-400",
    amber: "from-amber-500/20 to-amber-900/10 border-amber-500/30 text-amber-400",
  };
  const iconBox = accents[accent] || accents.blue;

  return (
    <div
      onClick={onClick}
      className={`rounded-2xl bg-white text-navy-950 p-5 shadow-lg border border-slate-200/80 transition-all duration-200 hover:-translate-y-0.5 hover:shadow-xl ${
        onClick ? "cursor-pointer" : ""
      }`}
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            {title}
          </p>
          <p className="mt-2 text-3xl font-extrabold tracking-tight text-navy-950">
            {value}
          </p>
          {subtitle && (
            <p className="mt-1.5 text-xs font-medium text-slate-500">{subtitle}</p>
          )}
        </div>
        <div
          className={`h-11 w-11 rounded-xl bg-gradient-to-br border flex items-center justify-center shrink-0 ${iconBox}`}
        >
          <Icon className="h-5 w-5" />
        </div>
      </div>
    </div>
  );
}
