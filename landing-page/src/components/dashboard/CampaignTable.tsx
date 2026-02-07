import { useState } from "react";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ArrowUpDown } from "lucide-react";
import type { CampaignRow } from "@/types/dashboard";

interface CampaignTableProps {
  campaigns: CampaignRow[];
}

type SortKey = keyof Pick<
  CampaignRow,
  "name" | "spend" | "impressions" | "clicks" | "ctr" | "cpc"
>;

type SortDir = "asc" | "desc";

const COLUMNS: { key: SortKey; label: string; format: (v: CampaignRow) => string }[] = [
  { key: "name", label: "Campaign", format: (r) => r.name },
  { key: "spend", label: "Spend", format: (r) => `$${r.spend.toFixed(2)}` },
  { key: "impressions", label: "Impressions", format: (r) => r.impressions.toLocaleString() },
  { key: "clicks", label: "Clicks", format: (r) => r.clicks.toLocaleString() },
  { key: "ctr", label: "CTR", format: (r) => `${r.ctr.toFixed(2)}%` },
  { key: "cpc", label: "CPC", format: (r) => `$${r.cpc.toFixed(2)}` },
];

export function CampaignTable({ campaigns }: CampaignTableProps) {
  const [sortKey, setSortKey] = useState<SortKey>("spend");
  const [sortDir, setSortDir] = useState<SortDir>("desc");

  function handleSort(key: SortKey) {
    if (key === sortKey) {
      setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    } else {
      setSortKey(key);
      setSortDir("desc");
    }
  }

  const sorted = [...campaigns].sort((a, b) => {
    const aVal = a[sortKey];
    const bVal = b[sortKey];
    if (typeof aVal === "string" && typeof bVal === "string") {
      return sortDir === "asc"
        ? aVal.localeCompare(bVal)
        : bVal.localeCompare(aVal);
    }
    const diff = (aVal as number) - (bVal as number);
    return sortDir === "asc" ? diff : -diff;
  });

  return (
    <Card className="border-border/40">
      <CardHeader className="pb-2">
        <CardTitle className="text-base font-medium">Campaigns</CardTitle>
      </CardHeader>
      <CardContent>
        <Table>
          <TableHeader>
            <TableRow>
              {COLUMNS.map((col) => (
                <TableHead
                  key={col.key}
                  className="cursor-pointer select-none hover:text-foreground"
                  onClick={() => handleSort(col.key)}
                >
                  <span className="flex items-center gap-1">
                    {col.label}
                    <ArrowUpDown className="h-3 w-3" />
                  </span>
                </TableHead>
              ))}
              <TableHead>Status</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {sorted.length === 0 ? (
              <TableRow>
                <TableCell
                  colSpan={COLUMNS.length + 1}
                  className="text-center text-muted-foreground py-8"
                >
                  No campaign data available
                </TableCell>
              </TableRow>
            ) : (
              sorted.map((row) => (
                <TableRow key={row.campaign_id}>
                  {COLUMNS.map((col) => (
                    <TableCell
                      key={col.key}
                      className={col.key === "name" ? "font-medium" : "tabular-nums"}
                    >
                      {col.format(row)}
                    </TableCell>
                  ))}
                  <TableCell>
                    <Badge
                      variant={row.status === "ACTIVE" ? "default" : "secondary"}
                      className={
                        row.status === "ACTIVE"
                          ? "bg-emerald-500/10 text-emerald-500 border-emerald-500/20"
                          : ""
                      }
                    >
                      {row.status}
                    </Badge>
                  </TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </CardContent>
    </Card>
  );
}
