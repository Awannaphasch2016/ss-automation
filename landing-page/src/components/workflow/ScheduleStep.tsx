import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { WorkflowLayout } from "./WorkflowLayout";
import { scheduleInterview } from "@/config/workflow-content";
import { cn } from "@/lib/utils";
import { CalendarDays, Clock, Mail } from "lucide-react";

function getCalendarDays(year: number, month: number) {
  const firstDay = new Date(year, month, 1).getDay();
  const daysInMonth = new Date(year, month + 1, 0).getDate();
  const days: (number | null)[] = [];

  // pad leading blanks (week starts Sunday)
  for (let i = 0; i < firstDay; i++) days.push(null);
  for (let d = 1; d <= daysInMonth; d++) days.push(d);
  return days;
}

const WEEKDAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];

export function ScheduleStep() {
  const navigate = useNavigate();
  const now = new Date();
  const year = now.getFullYear();
  const month = now.getMonth();
  const today = now.getDate();

  const [selectedDay, setSelectedDay] = useState<number | null>(null);
  const [selectedTime, setSelectedTime] = useState<string | null>(null);

  const days = getCalendarDays(year, month);
  const monthName = new Date(year, month).toLocaleString("en-US", {
    month: "long",
    year: "numeric",
  });

  // Weekdays only, future dates only
  const isSelectable = (day: number) => {
    const date = new Date(year, month, day);
    const dow = date.getDay();
    return day >= today && dow !== 0 && dow !== 6;
  };

  return (
    <WorkflowLayout
      currentStep={2}
      onNext={() => navigate("/workflow/interview")}
      nextLabel={scheduleInterview.cta}
    >
      <div className="space-y-1">
        <h2 className="text-xl font-semibold">{scheduleInterview.heading}</h2>
        <p className="text-sm text-muted-foreground">
          {scheduleInterview.subheading}
        </p>
      </div>

      <div className="mt-8 grid gap-8 lg:grid-cols-2">
        {/* Calendar */}
        <div className="rounded-lg border border-border p-5">
          <div className="flex items-center gap-2 mb-4">
            <CalendarDays className="h-4 w-4 text-primary" />
            <span className="font-medium">{monthName}</span>
          </div>

          <div className="grid grid-cols-7 gap-1 text-center text-xs">
            {WEEKDAYS.map((w) => (
              <div
                key={w}
                className="py-1.5 font-medium text-muted-foreground"
              >
                {w}
              </div>
            ))}
            {days.map((day, i) =>
              day === null ? (
                <div key={`blank-${i}`} />
              ) : (
                <button
                  key={day}
                  disabled={!isSelectable(day)}
                  onClick={() => setSelectedDay(day)}
                  className={cn(
                    "rounded-md py-2 text-sm transition-colors",
                    !isSelectable(day) &&
                      "text-muted-foreground/40 cursor-not-allowed",
                    isSelectable(day) &&
                      day !== selectedDay &&
                      "hover:bg-accent",
                    day === selectedDay &&
                      "bg-primary text-primary-foreground font-medium",
                    day === today &&
                      day !== selectedDay &&
                      "ring-1 ring-primary/50"
                  )}
                >
                  {day}
                </button>
              )
            )}
          </div>
        </div>

        {/* Time slots */}
        <div>
          <div className="flex items-center gap-2 mb-4">
            <Clock className="h-4 w-4 text-primary" />
            <span className="font-medium">Available times</span>
          </div>

          {selectedDay ? (
            <div className="space-y-2">
              {scheduleInterview.timeSlots.map((time) => (
                <button
                  key={time}
                  onClick={() => setSelectedTime(time)}
                  className={cn(
                    "w-full rounded-md border px-4 py-3 text-left text-sm transition-colors",
                    time === selectedTime
                      ? "border-primary bg-primary/10 text-foreground font-medium"
                      : "border-border hover:border-primary/50 hover:bg-accent"
                  )}
                >
                  {time}
                </button>
              ))}
            </div>
          ) : (
            <p className="text-sm text-muted-foreground py-8 text-center">
              Select a date to see available times
            </p>
          )}

          {selectedDay && selectedTime && (
            <div className="mt-6 flex items-start gap-3 rounded-md border border-primary/30 bg-primary/5 px-4 py-3">
              <Mail className="mt-0.5 h-4 w-4 text-primary shrink-0" />
              <p className="text-sm text-muted-foreground">
                {scheduleInterview.confirmationMessage}
              </p>
            </div>
          )}
        </div>
      </div>
    </WorkflowLayout>
  );
}
