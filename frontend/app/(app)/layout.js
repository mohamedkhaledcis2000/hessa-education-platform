import { Suspense } from "react";
import AppShell from "@/components/AppShell";
import { AuthProvider } from "@/lib/auth";

// Every app page depends on the signed-in user and the URL, so it streams in
// at request time inside this Suspense boundary.
export default function AppLayout({ children }) {
  return (
    <Suspense fallback={<div className="p-8 text-center text-sm text-slate-500">…</div>}>
      <AuthProvider>
        <AppShell>{children}</AppShell>
      </AuthProvider>
    </Suspense>
  );
}
