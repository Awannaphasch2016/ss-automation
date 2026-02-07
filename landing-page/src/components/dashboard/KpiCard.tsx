import { Card, CardContent } from "@/components/ui/card";
import type { KpiMetric } from "@/types/dashboard";

interface KpiCardProps {
  metric: KpiMetric;
  tier?: "hero" | "secondary";
}

export function KpiCard({ metric, tier = "secondary" }: KpiCardProps) {
  const isHero = tier === "hero";

  return (
    <Card className="border-border/40">
      <CardContent className={isHero ? "p-6" : "p-4"}>
        <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
          {metric.label}
        </p>
        <p
          className={`font-bold tracking-tight ${
            isHero ? "mt-2 text-3xl" : "mt-1 text-2xl"
          }`}
        >
          {metric.formatted}
        </p>
        {metric.delta !== null && metric.delta !== undefined && (
          <span
            className={`mt-1 inline-block rounded-full px-2 py-0.5 text-xs font-medium ${
              metric.delta >= 0
                ? "bg-emerald-500/10 text-emerald-500"
                : "bg-red-500/10 text-red-500"
            }`}
          >
            {metric.delta >= 0 ? "+" : ""}
            {metric.delta.toFixed(1)}%
          </span>
        )}
      </CardContent>
    </Card>
  );
}
