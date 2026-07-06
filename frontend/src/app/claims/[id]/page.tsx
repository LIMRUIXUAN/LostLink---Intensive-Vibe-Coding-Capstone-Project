import { ClaimStatus } from "@/components/ClaimStatus";
export default async function ClaimStatusPage({ params }: { params: Promise<{ id: string }> }) { const { id } = await params; return <ClaimStatus claimId={id} />; }
