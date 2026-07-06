import { Alert, Icon, PageHeader, SurfaceCard } from "@/components/ui";

const contacts = [
  { name: "Campus Security", use: "Suspicious items, immediate campus safety, and lost-property desk support", phone: "+60 3-0000 1111" },
  { name: "University Police", use: "Reported theft, weapons, severe crime, or immediate danger", phone: "999 / campus police line" },
  { name: "HEP (Hal Ehwal Pelajar)", use: "Student welfare, harassment support, and wellbeing referrals", phone: "+60 3-0000 2222" },
];

export default function EmergencyPage() { return <div className="receipt"><PageHeader eyebrow="Official help routes" title="Emergency directory" description="Use official campus routes. LostLink never asks users to confront another person or handle suspicious property." /><Alert tone="error"><strong>Immediate danger?</strong> Move to a safe place. Do not confront anyone or handle a suspicious package. Call 999.</Alert><div className="three-grid">{contacts.map((contact) => <SurfaceCard key={contact.name}><span className="metric-icon"><Icon name="support_agent" /></span><h2>{contact.name}</h2><p>{contact.use}</p><strong>{contact.phone}</strong></SurfaceCard>)}</div><p className="muted">Demo contact details must be replaced with campus-approved numbers before deployment.</p></div>; }
