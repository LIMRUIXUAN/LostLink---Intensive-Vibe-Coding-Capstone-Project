import { MatchDetail } from "@/components/MatchDetail";
export default async function MatchPage({ params, searchParams }: { params: Promise<{ id: string }>; searchParams: Promise<{ report?: string }> }) { const { id } = await params; const { report = "" } = await searchParams; return <MatchDetail id={id} reportId={report} />; }
