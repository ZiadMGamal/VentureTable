import type { CSSProperties, ReactNode } from 'react';
import { useCountUp, useInView } from '../hooks';

/** Fades and slides its children in when they scroll into view. */
export function Reveal({ children, delay = 0, className = '' }: { children: ReactNode; delay?: number; className?: string }) {
  const [ref, seen] = useInView<HTMLDivElement>();
  return (
    <div ref={ref} className={`reveal${seen ? ' in' : ''} ${className}`.trim()} style={{ '--d': `${delay}ms` } as CSSProperties}>
      {children}
    </div>
  );
}

/** A number that counts up when it becomes visible. */
export function CountUp({
  value, format, decimals = 0, duration,
}: { value: number; format?: (n: number) => string; decimals?: number; duration?: number }) {
  const [ref, seen] = useInView<HTMLSpanElement>();
  const v = useCountUp(value, seen, duration, decimals);
  return <span ref={ref}>{format ? format(v) : v.toLocaleString('en-US', { maximumFractionDigits: decimals })}</span>;
}
