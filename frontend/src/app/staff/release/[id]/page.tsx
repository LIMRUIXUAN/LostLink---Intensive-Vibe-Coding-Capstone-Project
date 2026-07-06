import { ReleaseReview } from "@/components/ReleaseReview";
export default async function ReleasePage({ params, searchParams }: { params: Promise<{ id: string }>; searchParams: Promise<{ claim?: string }> }) { const { id } = await params; const { claim = "" } = await searchParams; return <ReleaseReview itemId={id} claimId={claim} />; }
