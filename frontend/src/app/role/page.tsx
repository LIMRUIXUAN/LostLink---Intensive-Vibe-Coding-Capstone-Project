import Link from "next/link";
import { Alert, AppLink, Icon } from "@/components/ui";

export default function RolePage() {
  return (
    <div className="auth-shell">
      <section className="auth-visual">
        <p className="eyebrow light">LostLink demo access</p>
        <h1>Staff-controlled recovery for the whole campus.</h1>
        <p>Choose a demo role to explore the MVP. Production access must use server-backed campus authentication.</p>
      </section>
      <section className="auth-card">
        <p className="eyebrow">Demo access</p>
        <h1>Choose a role</h1>
        <Alert tone="info">This MVP uses a clearly marked mock role selector. Production access requires server-backed campus authentication.</Alert>
        <div className="role-grid">
          <Link className="role-card active" href="/"><Icon name="school" />Owner / finder</Link>
          <Link className="role-card" href="/staff"><Icon name="engineering" />Security staff</Link>
          <Link className="role-card" href="/admin/risk-flags"><Icon name="admin_panel_settings" />Administrator</Link>
        </div>
        <div className="form-actions">
          <AppLink href="/" icon="home">Continue to public app</AppLink>
          <AppLink href="/staff" variant="secondary" icon="dashboard">Open staff workspace</AppLink>
        </div>
      </section>
    </div>
  );
}
