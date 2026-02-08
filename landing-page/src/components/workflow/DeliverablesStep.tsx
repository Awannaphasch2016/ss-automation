import { WorkflowLayout } from "./WorkflowLayout";
import { deliverablesStep } from "@/config/workflow-content";
import {
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
} from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import {
  Globe,
  Megaphone,
  ExternalLink,
  PartyPopper,
} from "lucide-react";

const iconMap: Record<string, React.ReactNode> = {
  Globe: <Globe className="h-6 w-6" />,
  Megaphone: <Megaphone className="h-6 w-6" />,
};

export function DeliverablesStep() {
  return (
    <WorkflowLayout currentStep={4} hideNext>
      <div className="text-center">
        <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-full bg-primary/10 text-primary">
          <PartyPopper className="h-7 w-7" />
        </div>
        <h2 className="text-2xl font-semibold">{deliverablesStep.heading}</h2>
        <p className="mt-1 text-muted-foreground">
          {deliverablesStep.subheading}
        </p>
      </div>

      <div className="mt-10 grid gap-6 sm:grid-cols-2">
        {deliverablesStep.items.map((item) => (
          <Card
            key={item.title}
            className="group relative overflow-hidden transition-colors hover:border-primary/50"
          >
            <CardHeader>
              <div className="mb-2 flex h-11 w-11 items-center justify-center rounded-lg bg-primary/10 text-primary">
                {iconMap[item.icon]}
              </div>
              <CardTitle className="text-lg">{item.title}</CardTitle>
              <CardDescription>{item.description}</CardDescription>
            </CardHeader>
            <CardContent>
              <Button variant="outline" className="w-full gap-2" asChild>
                <a href={item.href} target="_blank" rel="noopener noreferrer">
                  {item.linkText}
                  <ExternalLink className="h-3.5 w-3.5" />
                </a>
              </Button>
            </CardContent>
          </Card>
        ))}
      </div>

      <p className="mt-10 text-center text-sm text-muted-foreground">
        {deliverablesStep.closing}
      </p>
    </WorkflowLayout>
  );
}
