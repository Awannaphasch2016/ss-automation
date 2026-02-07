import { KpiCard } from "./KpiCard";
import type { KpiMetric } from "@/types/dashboard";

interface KpiGridProps {
  kpis: KpiMetric[];
}

export function KpiGrid({ kpis }: KpiGridProps) {
  // First 4 KPIs are hero tier (Spend, Conversions, CPA, CTR)
  // Next 4 are secondary tier (CPC, CPM, Impressions, Reach)
  const heroKpis = kpis.slice(0, 4);
  const secondaryKpis = kpis.slice(4);

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        {heroKpis.map((kpi) => (
          <KpiCard key={kpi.label} metric={kpi} tier="hero" />
        ))}
      </div>
      {secondaryKpis.length > 0 && (
        <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
          {secondaryKpis.map((kpi) => (
            <KpiCard key={kpi.label} metric={kpi} tier="secondary" />
          ))}
        </div>
      )}
    </div>
  );
}
