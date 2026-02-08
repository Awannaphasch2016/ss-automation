import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { WorkflowLayout } from "./WorkflowLayout";
import { Input } from "@/components/ui/input";
import { intakeForm } from "@/config/workflow-content";

export function IntakeStep() {
  const navigate = useNavigate();
  const [form, setForm] = useState({
    name: "",
    email: "",
    company: "",
    about: "",
  });

  const { fields } = intakeForm;

  return (
    <WorkflowLayout
      currentStep={1}
      onNext={() => navigate("/workflow/schedule")}
      nextLabel={intakeForm.cta}
    >
      <div className="space-y-1">
        <h2 className="text-xl font-semibold">{intakeForm.heading}</h2>
        <p className="text-sm text-muted-foreground">
          {intakeForm.subheading}
        </p>
      </div>

      <div className="mt-8 space-y-6">
        {/* Name */}
        <div className="space-y-2">
          <label className="text-sm font-medium">{fields.name.label}</label>
          <Input
            placeholder={fields.name.placeholder}
            value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
          />
        </div>

        {/* Email */}
        <div className="space-y-2">
          <label className="text-sm font-medium">{fields.email.label}</label>
          <Input
            type="email"
            placeholder={fields.email.placeholder}
            value={form.email}
            onChange={(e) => setForm({ ...form, email: e.target.value })}
          />
        </div>

        {/* Company */}
        <div className="space-y-2">
          <label className="text-sm font-medium">
            {fields.company.label}
          </label>
          <Input
            placeholder={fields.company.placeholder}
            value={form.company}
            onChange={(e) => setForm({ ...form, company: e.target.value })}
          />
        </div>

        {/* About */}
        <div className="space-y-2">
          <label className="text-sm font-medium">{fields.about.label}</label>
          <textarea
            className="flex min-h-[120px] w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
            placeholder={fields.about.placeholder}
            value={form.about}
            onChange={(e) => setForm({ ...form, about: e.target.value })}
          />
        </div>
      </div>
    </WorkflowLayout>
  );
}
