import Link from "next/link";
import type { ComponentPropsWithoutRef, ReactNode } from "react";

type IconProps = {
  name: string;
  filled?: boolean;
  className?: string;
  "aria-hidden"?: boolean;
};

export function Icon({ name, filled = false, className = "", ...props }: IconProps) {
  return (
    <span
      className={`material-symbols-outlined ${filled ? "icon-filled" : ""} ${className}`}
      aria-hidden={props["aria-hidden"] ?? true}
    >
      {name}
    </span>
  );
}

type ButtonVariant = "primary" | "secondary" | "danger" | "ghost";

export function buttonClass(variant: ButtonVariant = "primary", extra = "") {
  return `ui-button ui-button-${variant} ${extra}`.trim();
}

type AppButtonProps = ComponentPropsWithoutRef<"button"> & {
  variant?: ButtonVariant;
  icon?: string;
};

export function AppButton({ variant = "primary", icon, className = "", children, ...props }: AppButtonProps) {
  return (
    <button className={buttonClass(variant, className)} {...props}>
      {icon && <Icon name={icon} />}
      <span>{children}</span>
    </button>
  );
}

type AppLinkProps = ComponentPropsWithoutRef<typeof Link> & {
  variant?: ButtonVariant;
  icon?: string;
};

export function AppLink({ variant = "primary", icon, className = "", children, ...props }: AppLinkProps) {
  return (
    <Link className={buttonClass(variant, className)} {...props}>
      {icon && <Icon name={icon} />}
      <span>{children}</span>
    </Link>
  );
}

export function SurfaceCard({
  children,
  className = "",
  tone = "default",
}: {
  children: ReactNode;
  className?: string;
  tone?: "default" | "glass" | "accent" | "private";
}) {
  return <section className={`surface-card surface-card-${tone} ${className}`.trim()}>{children}</section>;
}

export function PageHeader({
  eyebrow,
  title,
  description,
  actions,
}: {
  eyebrow?: string;
  title: string;
  description?: string;
  actions?: ReactNode;
}) {
  return (
    <header className="page-heading">
      <div>
        {eyebrow && <p className="eyebrow">{eyebrow}</p>}
        <h1>{title}</h1>
        {description && <p className="lede">{description}</p>}
      </div>
      {actions && <div className="page-heading-actions">{actions}</div>}
    </header>
  );
}

export function EmptyState({
  icon = "inventory_2",
  title,
  children,
}: {
  icon?: string;
  title: string;
  children?: ReactNode;
}) {
  return (
    <div className="empty-state">
      <Icon name={icon} />
      <strong>{title}</strong>
      {children && <p>{children}</p>}
    </div>
  );
}

export function Alert({
  tone = "info",
  children,
  role,
}: {
  tone?: "info" | "error" | "warning" | "success";
  children: ReactNode;
  role?: string;
}) {
  return (
    <div className={`alert alert-${tone}`} role={role}>
      {children}
    </div>
  );
}

export function FieldIcon({ name }: { name: string }) {
  return <Icon name={name} className="field-icon" />;
}

export function MetricCard({ icon, value, label, meta }: { icon: string; value: number | string; label: string; meta: string }) {
  return (
    <article className="metric-card">
      <div>
        <span className="metric-icon"><Icon name={icon} /></span>
        <strong>{value}</strong>
      </div>
      <p>{label}</p>
      <small>{meta}</small>
    </article>
  );
}
