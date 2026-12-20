import { LangProvider } from "@/lib/i18n";
import "./globals.css";

export const metadata = {
  title: "Education Center Platform",
  description: "Enrollment, scheduling, attendance, payments and assignments in one place.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="ar" dir="rtl">
      <body className="antialiased">
        <LangProvider>{children}</LangProvider>
      </body>
    </html>
  );
}
