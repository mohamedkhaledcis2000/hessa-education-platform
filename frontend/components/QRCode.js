"use client";

import QR from "qrcode";
import { useEffect, useState } from "react";

// Renders the student card QR code locally (no third-party QR service sees the token).
export default function QRCode({ value, size = 120 }) {
  const [src, setSrc] = useState("");
  useEffect(() => {
    if (value) QR.toDataURL(String(value), { width: size, margin: 1 }).then(setSrc).catch(() => setSrc(""));
  }, [value, size]);
  // eslint-disable-next-line @next/next/no-img-element
  return src ? <img src={src} width={size} height={size} alt="QR" /> : <div style={{ width: size, height: size }} />;
}
