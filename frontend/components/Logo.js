// The HESSA mark and word mark.
export default function Logo({ light = false, size = 32 }) {
  const color = light ? "#ffffff" : "#805ec0";
  return (
    <div className="flex items-center gap-2" style={{ color }}>
      <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true">
        <rect x="0" y="0" width="9" height="32" rx="2.5" fill="currentColor" />
        <rect x="23" y="0" width="9" height="32" rx="2.5" fill="currentColor" />
        <rect x="9" y="13.5" width="14" height="5" fill="currentColor" />
        <rect x="13" y="6.5" width="6" height="5" fill="currentColor" opacity="0.55" />
      </svg>
      <span style={{ fontSize: size * 0.7 }} className="font-extrabold tracking-tight">HESSA</span>
    </div>
  );
}
