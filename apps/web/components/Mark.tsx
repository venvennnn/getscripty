import Link from "next/link";

export function Mark({ className = "h-8 w-8" }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" fill="none" className={className} aria-hidden="true">
      <rect
        x="3.5"
        y="8"
        width="25"
        height="18.5"
        rx="3"
        stroke="currentColor"
        strokeWidth="1.75"
      />
      <path d="M3.5 14.5h25" stroke="currentColor" strokeWidth="1.75" />
      <path
        d="M8 8.2 12 14.3M14.2 8.2 18.2 14.3M20.4 8.2 24.4 14.3"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
      />
      <path
        d="M11 21.2 14.2 24.4 21.5 16.6"
        stroke="#4A7BA6"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export function Wordmark({ href = "/" }: { href?: string }) {
  return (
    <Link href={href} className="inline-flex min-h-11 items-center gap-2 text-ink">
      <Mark />
      <span className="font-display text-3xl leading-none">Scripty</span>
    </Link>
  );
}
