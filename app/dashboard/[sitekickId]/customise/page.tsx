import { CustomiseSitekickView } from "@/components/customise-sitekick/CustomiseSitekickView";

export default async function CustomisePage({
  params,
}: {
  params: Promise<{ sitekickId: string }>;
}) {
  const { sitekickId } = await params;
  return <CustomiseSitekickView sitekickId={sitekickId} />;
}
