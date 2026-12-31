import { Fragment } from "react";

const INLINE = /(\*\*.+?\*\*|\[[^\]]+\]\(https?:\/\/[^\s)]+\)|\*[^\s*](?:[^*]*[^\s*])?\*)/g;

function formatInline(line: string) {
  return line.split(INLINE).map((part, i) => {
    if (i % 2 === 0) return <Fragment key={i}>{part}</Fragment>;
    if (part.startsWith("**")) return <strong key={i}>{part.slice(2, -2)}</strong>;
    if (part.startsWith("*")) return <em key={i}>{part.slice(1, -1)}</em>;
    const [, label, url] = part.match(/^\[([^\]]+)\]\((.+)\)$/) ?? [];
    return (
      <a key={i} href={url} target="_blank" rel="noopener noreferrer" className="underline underline-offset-2">
        {label}
      </a>
    );
  });
}

/** Shows the simple Markdown that the assistant writes: bold and italic text, links, headings and bullets. */
export function FormattedText({ text }: { text: string }) {
  return (
    <>
      {text.split("\n").map((line, i) => {
        const bullet = line.match(/^\s*[*-]\s+(.*)$/);
        const heading = line.match(/^#{1,6}\s+(.*)$/);
        if (bullet) {
          return (
            <span key={i} className="flex gap-2">
              <span aria-hidden="true">•</span>
              <span>{formatInline(bullet[1])}</span>
            </span>
          );
        }
        return (
          <span key={i} className="block min-h-[0.75em]">
            {heading ? <strong>{heading[1]}</strong> : formatInline(line)}
          </span>
        );
      })}
    </>
  );
}
