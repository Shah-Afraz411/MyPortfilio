import { Fragment } from "react";

function withBold(line: string) {
  return line.split(/\*\*(.+?)\*\*/g).map((part, i) =>
    i % 2 === 1 ? <strong key={i}>{part}</strong> : <Fragment key={i}>{part}</Fragment>
  );
}

/** Shows the simple Markdown that the assistant writes: bold text, headings and bullets. */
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
              <span>{withBold(bullet[1])}</span>
            </span>
          );
        }
        return (
          <span key={i} className="block min-h-[0.75em]">
            {heading ? <strong>{heading[1]}</strong> : withBold(line)}
          </span>
        );
      })}
    </>
  );
}
