import { ClaimReview } from "@/components/ClaimReview";
export default async function ClaimReviewPage({ params }: { params: Promise<{ id: string }> }) { const { id } = await params; return <ClaimReview claimId={id} />; }
