import { CreateSitekickForm } from "@/components/create-sitekick/CreateSitekickForm";
import { Footer } from "@/components/layout/Footer";

export default function Home() {
  return (
    <div className="relative flex flex-1 flex-col w-full min-h-0 min-w-0">
      {/* Subtle background glow effect */}
      <div className="pointer-events-none absolute inset-x-0 top-0 h-80 overflow-hidden" aria-hidden>
        <div className="absolute left-1/2 -translate-x-1/2 -top-24 h-72 w-[600px] rounded-full bg-primary/[0.04] blur-3xl" />
        <div className="absolute left-1/2 -translate-x-1/2 -top-10 h-40 w-[400px] rounded-full bg-primary/[0.06] blur-2xl" />
      </div>
      <div className="relative flex flex-1 items-center justify-center py-16 px-4 sm:px-6 lg:px-8 w-full">
        <CreateSitekickForm />
      </div>
      <Footer className="mt-auto w-full shrink-0" />
    </div>
  );
}
