import { useNavigate } from "react-router-dom";
import { workflowSteps } from "@/config/workflow-content";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { ArrowLeft } from "lucide-react";

interface WorkflowLayoutProps {
  currentStep: number;
  children: React.ReactNode;
  onNext?: () => void;
  nextLabel?: string;
  hideNext?: boolean;
}

export function WorkflowLayout({
  currentStep,
  children,
  onNext,
  nextLabel,
  hideNext = false,
}: WorkflowLayoutProps) {
  const navigate = useNavigate();
  const step = workflowSteps[currentStep - 1];
  const prevStep = currentStep > 1 ? workflowSteps[currentStep - 2] : null;

  return (
    <div className="min-h-screen bg-background text-foreground">
      {/* Header */}
      <div className="border-b border-border/40">
        <div className="mx-auto max-w-3xl px-6 py-6">
          {prevStep && (
            <button
              onClick={() => navigate(prevStep.path)}
              className="mb-4 flex items-center gap-1.5 text-sm text-muted-foreground hover:text-foreground transition-colors"
            >
              <ArrowLeft className="h-4 w-4" />
              Back
            </button>
          )}

          {/* Stepper */}
          <div className="flex items-center gap-0">
            {workflowSteps.map((s, i) => (
              <div key={s.number} className="flex items-center">
                {/* Step circle */}
                <div
                  className={cn(
                    "flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-sm font-medium transition-all",
                    s.number < currentStep &&
                      "bg-primary text-primary-foreground",
                    s.number === currentStep &&
                      "bg-primary text-primary-foreground ring-2 ring-primary/30 ring-offset-2 ring-offset-background",
                    s.number > currentStep &&
                      "border border-border text-muted-foreground"
                  )}
                >
                  {s.number < currentStep ? (
                    <svg
                      className="h-4 w-4"
                      fill="none"
                      viewBox="0 0 24 24"
                      stroke="currentColor"
                      strokeWidth={2.5}
                    >
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        d="M5 13l4 4L19 7"
                      />
                    </svg>
                  ) : (
                    s.number
                  )}
                </div>

                {/* Connector line */}
                {i < workflowSteps.length - 1 && (
                  <div
                    className={cn(
                      "h-[2px] w-12 sm:w-20 transition-colors",
                      s.number < currentStep
                        ? "bg-primary"
                        : "bg-border"
                    )}
                  />
                )}
              </div>
            ))}
          </div>

          {/* Step title */}
          <div className="mt-6">
            <p className="text-xs font-medium uppercase tracking-widest text-primary">
              Step {step.number} of {workflowSteps.length}
            </p>
            <h1 className="mt-1 font-display text-2xl font-semibold sm:text-3xl">
              {step.title}
            </h1>
            <p className="mt-1 text-muted-foreground">{step.description}</p>
          </div>
        </div>
      </div>

      {/* Content */}
      <div className="mx-auto max-w-3xl px-6 py-10">{children}</div>

      {/* Footer action */}
      {!hideNext && onNext && (
        <div className="border-t border-border/40">
          <div className="mx-auto flex max-w-3xl justify-end px-6 py-6">
            <Button size="lg" onClick={onNext}>
              {nextLabel || "Continue"}
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}
