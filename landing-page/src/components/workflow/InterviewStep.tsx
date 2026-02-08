import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { WorkflowLayout } from "./WorkflowLayout";
import { interviewStep } from "@/config/workflow-content";
import { cn } from "@/lib/utils";
import {
  Mic,
  Clock,
  CheckCircle2,
  Circle,
  MessageSquare,
} from "lucide-react";

export function InterviewStep() {
  const navigate = useNavigate();
  const [completedTopics, setCompletedTopics] = useState<Set<number>>(
    new Set()
  );

  const toggleTopic = (index: number) => {
    setCompletedTopics((prev) => {
      const next = new Set(prev);
      if (next.has(index)) {
        next.delete(index);
      } else {
        next.add(index);
      }
      return next;
    });
  };

  const allDone = completedTopics.size === interviewStep.topics.length;
  const progress = Math.round(
    (completedTopics.size / interviewStep.topics.length) * 100
  );

  return (
    <WorkflowLayout
      currentStep={3}
      onNext={() => navigate("/workflow/deliverables")}
      nextLabel={interviewStep.cta}
    >
      <div className="space-y-1">
        <h2 className="text-xl font-semibold">{interviewStep.heading}</h2>
        <p className="text-sm text-muted-foreground">
          {interviewStep.subheading}
        </p>
      </div>

      {/* Status bar */}
      <div className="mt-8 rounded-lg border border-border p-5">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div
              className={cn(
                "flex h-10 w-10 items-center justify-center rounded-full",
                allDone
                  ? "bg-green-500/10 text-green-500"
                  : "bg-primary/10 text-primary"
              )}
            >
              {allDone ? (
                <CheckCircle2 className="h-5 w-5" />
              ) : (
                <Mic className="h-5 w-5" />
              )}
            </div>
            <div>
              <p className="text-sm font-medium">
                {allDone ? "Interview Complete" : "Interview In Progress"}
              </p>
              <p className="text-xs text-muted-foreground">
                {completedTopics.size} of {interviewStep.topics.length} topics
                covered
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2 text-xs text-muted-foreground">
            <Clock className="h-3.5 w-3.5" />
            {interviewStep.duration}
          </div>
        </div>

        {/* Progress bar */}
        <div className="mt-4 h-1.5 w-full rounded-full bg-border">
          <div
            className={cn(
              "h-full rounded-full transition-all duration-500",
              allDone ? "bg-green-500" : "bg-primary"
            )}
            style={{ width: `${progress}%` }}
          />
        </div>
      </div>

      {/* Topics checklist */}
      <div className="mt-6 space-y-2">
        {interviewStep.topics.map((topic, i) => {
          const done = completedTopics.has(i);
          return (
            <button
              key={i}
              onClick={() => toggleTopic(i)}
              className={cn(
                "flex w-full items-start gap-4 rounded-lg border px-5 py-4 text-left transition-all",
                done
                  ? "border-primary/30 bg-primary/5"
                  : "border-border hover:border-primary/30 hover:bg-accent/50"
              )}
            >
              <div className="mt-0.5 shrink-0">
                {done ? (
                  <CheckCircle2 className="h-5 w-5 text-primary" />
                ) : (
                  <Circle className="h-5 w-5 text-muted-foreground/50" />
                )}
              </div>
              <div>
                <p
                  className={cn(
                    "text-sm font-medium",
                    done && "text-primary"
                  )}
                >
                  {topic.title}
                </p>
                <p className="mt-0.5 text-xs text-muted-foreground">
                  {topic.description}
                </p>
              </div>
            </button>
          );
        })}
      </div>

      {/* Transcript hint */}
      <div className="mt-8 flex items-start gap-3 rounded-md bg-accent/30 px-4 py-3">
        <MessageSquare className="mt-0.5 h-4 w-4 text-primary shrink-0" />
        <p className="text-xs text-muted-foreground">
          A full transcript of the interview is recorded and used to build your
          marketing strategy, landing page copy, and ad campaigns.
        </p>
      </div>
    </WorkflowLayout>
  );
}
