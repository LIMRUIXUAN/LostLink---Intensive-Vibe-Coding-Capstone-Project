import { ClaimFlow } from "@/components/ClaimFlow";

export default async function MatchPage({ params, searchParams }: { params: Promise<{ id: string }>; searchParams: Promise<{ report?: string }> }) {
  const { id } = await params;
  const { report = "" } = await searchParams;
  return <ClaimFlow itemId={id} reportId={report} />;
}
