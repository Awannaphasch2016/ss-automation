import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from "recharts";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { DailyMetric } from "@/types/dashboard";

interface TrendLineChartProps {
  daily: DailyMetric[];
}

function formatDate(dateStr: string): string {
  const d = new Date(dateStr + "T00:00:00");
  return d.toLocaleDateString("en-US", { month: "short", day: "numeric" });
}

export function TrendLineChart({ daily }: TrendLineChartProps) {
  const data = daily.map((d) => ({
    ...d,
    dateLabel: formatDate(d.date),
  }));

  return (
    <Card className="border-border/40">
      <CardHeader className="pb-2">
        <CardTitle className="text-base font-medium">CTR & CPC Trend</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="h-[300px]">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={data}>
              <CartesianGrid
                strokeDasharray="3 3"
                className="stroke-border/30"
              />
              <XAxis
                dataKey="dateLabel"
                tick={{ fontSize: 12 }}
                className="text-muted-foreground"
              />
              <YAxis
                yAxisId="ctr"
                orientation="left"
                tick={{ fontSize: 12 }}
                tickFormatter={(v: number) => `${v}%`}
                className="text-muted-foreground"
              />
              <YAxis
                yAxisId="cpc"
                orientation="right"
                tick={{ fontSize: 12 }}
                tickFormatter={(v: number) => `$${v}`}
                className="text-muted-foreground"
              />
              <Tooltip
                formatter={(value, name) => {
                  const v = Number(value);
                  if (name === "CTR") return [`${v.toFixed(2)}%`, name];
                  return [`$${v.toFixed(2)}`, name];
                }}
                contentStyle={{
                  backgroundColor: "hsl(var(--card))",
                  borderColor: "hsl(var(--border))",
                  borderRadius: "8px",
                }}
              />
              <Legend />
              <Line
                yAxisId="ctr"
                type="monotone"
                dataKey="ctr"
                name="CTR"
                stroke="#10b981"
                strokeWidth={2}
                dot={false}
              />
              <Line
                yAxisId="cpc"
                type="monotone"
                dataKey="cpc"
                name="CPC"
                stroke="#eab308"
                strokeWidth={2}
                dot={false}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </CardContent>
    </Card>
  );
}
