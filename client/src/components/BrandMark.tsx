interface BrandMarkProps {
  compact?: boolean;
}

export function BrandMark({ compact = false }: BrandMarkProps) {
  return (
    <div className={`brand-lockup${compact ? " brand-lockup--compact" : ""}`}>
      <svg className="brand-mark" viewBox="0 0 44 44" aria-hidden="true">
        <path d="M22 3.5 39 13v18L22 40.5 5 31V13L22 3.5Z" />
        <path d="m13.5 28.5 8.5-17 8.5 17M17 22h10" />
      </svg>
      <div>
        <strong>Arena Fighter</strong>
        {!compact && <span>Competitive systems online</span>}
      </div>
    </div>
  );
}
