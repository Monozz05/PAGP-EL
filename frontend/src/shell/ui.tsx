/* WAVE TWIN design-system primitives. Styling lives in shell.css (wt-* classes, tokens). */
import { useEffect, useId, useRef, useState, type ReactNode } from "react";
import { linkClick } from "./router";

export function Icon({ name, size = 18 }: { name: string; size?: number }) {
  const paths: Record<string, string> = {
    overview: "M3 3h8v8H3zM13 3h8v5h-8zM13 10h8v11h-8zM3 13h8v8H3z",
    demo: "M5 3l15 9-15 9z",
    city: "M3 21V8l6-3v16M9 21V3l7 3v15M16 21V11l5-2v12M1 21h22",
    radio: "M12 21V9m-3 12h6M8 6a6 6 0 0 0 0 8m8-8a6 6 0 0 1 0 8M4 3a11 11 0 0 0 0 14m16-14a11 11 0 0 1 0 14",
    coverage: "M3 3h18v18H3zM3 9h18M3 15h18M9 3v18M15 3v18",
    compare: "M7 3v18M17 3v18M3 8h8M13 16h8M3 8l3-3M3 8l3 3M21 16l-3-3M21 16l-3 3",
    flask: "M9 3h6M10 3v6L4 19a1.5 1.5 0 0 0 1.3 2h13.4A1.5 1.5 0 0 0 20 19l-6-10V3M7 14h10",
    chart: "M3 21h18M6 17V9M11 17V4M16 17v-6M21 17v-9",
    chip: "M6 6h12v12H6zM9 9h6v6H9zM9 2v4m6-4v4M9 18v4m6-4v4M2 9h4m-4 6h4m12-6h4m-4 6h4",
    library: "M4 4h4v16H4zM10 4h4v16h-4zM16 5l4 1-3 14-4-1z",
    settings: "M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z",
    check: "m5 12 4 4L19 6",
    collapse: "M15 6l-6 6 6 6",
    expand: "M9 6l6 6-6 6",
    external: "M14 4h6v6M20 4l-9 9M18 14v6H4V6h6",
    download: "M12 3v12m-5-5 5 5 5-5M4 17v4h16v-4",
    close: "M6 6l12 12M18 6 6 18",
    warning: "M12 3 2 21h20zM12 10v5M12 18v.5",
    info: "M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20zM12 11v6M12 7v.5",
    fullscreen: "M3 9V3h6M15 3h6v6M3 15v6h6M21 15v6h-6",
    search: "M15 15l6 6M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0",
  };
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={paths[name] ?? paths.info} />
    </svg>
  );
}

export function Button({
  children,
  variant = "default",
  icon,
  title,
  ...rest
}: React.ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "default" | "primary" | "ghost" | "danger"; icon?: string }) {
  return (
    <button {...rest} title={title} className={`wt-btn wt-btn-${variant} ${rest.className ?? ""}`}>
      {icon && <Icon name={icon} size={15} />}
      {children}
    </button>
  );
}

export function Link({ href, children, className, title }: { href: string; children: ReactNode; className?: string; title?: string }) {
  return (
    <a href={href} className={className ?? "wt-link"} title={title} onClick={linkClick}>
      {children}
    </a>
  );
}

export type Tone = "ok" | "warn" | "bad" | "info" | "neutral";
/** Status chip with a shape glyph so state is not conveyed by colour alone. */
export function Status({ tone, children, title }: { tone: Tone; children: ReactNode; title?: string }) {
  const glyph = { ok: "●", warn: "▲", bad: "■", info: "◆", neutral: "○" }[tone];
  return (
    <span className={`wt-status wt-${tone}`} title={title}>
      <span aria-hidden="true">{glyph}</span>
      {children}
    </span>
  );
}

export function Metric({ label, value, unit, note }: { label: string; value: ReactNode; unit?: string; note?: string }) {
  return (
    <div className="wt-metric" title={note}>
      <span>{label}</span>
      <strong>
        {value}
        {unit && <small> {unit}</small>}
      </strong>
      {note && <em>{note}</em>}
    </div>
  );
}

export function Panel({
  title,
  eyebrow,
  actions,
  children,
  className,
  id,
}: {
  title?: ReactNode;
  eyebrow?: string;
  actions?: ReactNode;
  children: ReactNode;
  className?: string;
  id?: string;
}) {
  return (
    <section className={`wt-panel ${className ?? ""}`} id={id}>
      {(title || eyebrow || actions) && (
        <header className="wt-panel-head">
          <div>
            {eyebrow && <p className="wt-eyebrow">{eyebrow}</p>}
            {title && <h2>{title}</h2>}
          </div>
          {actions && <div className="wt-panel-actions">{actions}</div>}
        </header>
      )}
      {children}
    </section>
  );
}

export function Collapsible({ title, children, open = false }: { title: ReactNode; children: ReactNode; open?: boolean }) {
  return (
    <details className="wt-collapsible" open={open}>
      <summary>{title}</summary>
      <div>{children}</div>
    </details>
  );
}

export function Tabs<T extends string>({ value, options, onChange, label }: { value: T; options: readonly (T | [T, string])[]; onChange: (v: T) => void; label: string }) {
  return (
    <div className="wt-tabs" role="tablist" aria-label={label}>
      {options.map((o) => {
        const [id, text] = Array.isArray(o) ? o : [o, o];
        return (
          <button key={id} role="tab" aria-selected={value === id} className={value === id ? "active" : ""} onClick={() => onChange(id)}>
            {text}
          </button>
        );
      })}
    </div>
  );
}

export function Loading({ children = "Loading…" }: { children?: ReactNode }) {
  return (
    <div className="wt-loading" role="status">
      <span className="wt-spinner" aria-hidden="true" />
      {children}
    </div>
  );
}

export function ErrorMessage({ error, retry, title = "Unable to load" }: { error: string; retry?: () => void; title?: string }) {
  return (
    <div className="wt-error" role="alert">
      <Icon name="warning" />
      <div>
        <strong>{title}</strong>
        <p>{error}</p>
      </div>
      {retry && (
        <Button onClick={retry} variant="ghost">
          Retry
        </Button>
      )}
    </div>
  );
}

export function Empty({ title, children, action }: { title: string; children?: ReactNode; action?: ReactNode }) {
  return (
    <div className="wt-empty">
      <strong>{title}</strong>
      {children && <p>{children}</p>}
      {action}
    </div>
  );
}

export function Notice({ tone = "info", children, title }: { tone?: Tone; children: ReactNode; title?: string }) {
  return (
    <div className={`wt-notice wt-${tone}`}>
      <Icon name={tone === "warn" || tone === "bad" ? "warning" : "info"} size={16} />
      <div>
        {title && <strong>{title}</strong>}
        <div>{children}</div>
      </div>
    </div>
  );
}

/** Keyboard- and hover-accessible help text for compact scientific controls. */
export function Hint({ children, label = "More information" }: { children: ReactNode; label?: string }) {
  const id = useId();
  const [open, setOpen] = useState(false);
  return (
    <span className="wt-hint" onMouseEnter={() => setOpen(true)} onMouseLeave={() => setOpen(false)}>
      <button type="button" aria-label={label} aria-describedby={open ? id : undefined} onFocus={() => setOpen(true)} onBlur={() => setOpen(false)} onClick={() => setOpen(!open)}>
        <Icon name="info" size={13} />
      </button>
      {open && (
        <span role="tooltip" id={id}>
          {children}
        </span>
      )}
    </span>
  );
}

export function Dialog({ title, children, onClose }: { title: string; children: ReactNode; onClose: () => void }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const previous = document.activeElement as HTMLElement | null;
    ref.current?.focus();
    const key = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", key);
    return () => {
      window.removeEventListener("keydown", key);
      previous?.focus();
    };
  }, [onClose]);
  return (
    <div className="wt-dialog-backdrop" onClick={onClose}>
      <div className="wt-dialog" role="dialog" aria-modal="true" aria-label={title} tabIndex={-1} ref={ref} onClick={(e) => e.stopPropagation()}>
        <header>
          <h2>{title}</h2>
          <Button variant="ghost" icon="close" aria-label="Close dialog" onClick={onClose} />
        </header>
        <div className="wt-dialog-body">{children}</div>
      </div>
    </div>
  );
}

export type Column<T> = { key: string; label: ReactNode; render: (row: T) => ReactNode; numeric?: boolean; title?: string };
export function DataTable<T>({ rows, columns, rowKey, empty = "No rows", caption, maxHeight }: { rows: T[]; columns: Column<T>[]; rowKey: (r: T) => string; empty?: string; caption?: string; maxHeight?: number }) {
  return (
    <div className="wt-table" style={maxHeight ? { maxHeight } : undefined}>
      <table>
        {caption && <caption>{caption}</caption>}
        <thead>
          <tr>
            {columns.map((c) => (
              <th key={c.key} className={c.numeric ? "num" : ""} title={c.title}>
                {c.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.length === 0 ? (
            <tr>
              <td colSpan={columns.length} className="wt-table-empty">
                {empty}
              </td>
            </tr>
          ) : (
            rows.map((r) => (
              <tr key={rowKey(r)}>
                {columns.map((c) => (
                  <td key={c.key} className={c.numeric ? "num" : ""}>
                    {c.render(r)}
                  </td>
                ))}
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  );
}

export function Pager({ offset, limit, total, onChange, label = "items" }: { offset: number; limit: number; total: number; onChange: (o: number) => void; label?: string }) {
  return (
    <div className="wt-pager">
      <Button disabled={offset === 0} onClick={() => onChange(Math.max(0, offset - limit))}>
        Previous
      </Button>
      <span>
        {total === 0 ? `No ${label}` : `${offset + 1}–${Math.min(offset + limit, total)} of ${total} ${label}`}
      </span>
      <Button disabled={offset + limit >= total} onClick={() => onChange(offset + limit)}>
        Next
      </Button>
    </div>
  );
}
