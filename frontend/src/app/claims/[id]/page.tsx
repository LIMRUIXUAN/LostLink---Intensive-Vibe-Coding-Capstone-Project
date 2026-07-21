import { ClaimStatus } from "@/components/ClaimStatus";
export default async function ClaimPage({ params }: { params: Promise<{ id: string }> }) { const { id } = await params; return <ClaimStatus id={id} />; }
