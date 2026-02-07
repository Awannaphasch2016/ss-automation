import { CalendarIcon } from "lucide-react";
import { format } from "date-fns";
import { useState } from "react";
import type { DateRange as DayPickerRange } from "react-day-picker";

import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Calendar } from "@/components/ui/calendar";
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover";
import type { DateRange } from "@/types/dashboard";

interface DateRangeSelectorProps {
  value: DateRange;
  onChange: (range: DateRange) => void;
}

function toDate(dateStr: string): Date {
  const [y, m, d] = dateStr.split("-").map(Number);
  return new Date(y, m - 1, d);
}

export function DateRangeSelector({ value, onChange }: DateRangeSelectorProps) {
  const [open, setOpen] = useState(false);

  const selected: DayPickerRange = {
    from: toDate(value.since),
    to: toDate(value.until),
  };

  function handleSelect(range: DayPickerRange | undefined) {
    if (!range?.from) return;
    const since = format(range.from, "yyyy-MM-dd");
    const until = range.to ? format(range.to, "yyyy-MM-dd") : since;
    onChange({ since, until });
    if (range.to) setOpen(false);
  }

  const from = toDate(value.since);
  const to = toDate(value.until);
  const label = `${format(from, "MMM d, yyyy")} \u2013 ${format(to, "MMM d, yyyy")}`;

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <Button
          variant="outline"
          className={cn("w-[280px] justify-start text-left font-normal")}
        >
          <CalendarIcon className="mr-2 h-4 w-4" />
          {label}
        </Button>
      </PopoverTrigger>
      <PopoverContent className="w-auto p-0" align="end">
        <Calendar
          mode="range"
          defaultMonth={from}
          selected={selected}
          onSelect={handleSelect}
          numberOfMonths={2}
        />
      </PopoverContent>
    </Popover>
  );
}
