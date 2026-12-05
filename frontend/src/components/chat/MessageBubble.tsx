import { splitCitations } from "../../lib/cite";
import { CitePill } from "../ui/badge";
import { useCitationDrawer } from "../../store/useCitationDrawer";
import type { ChatMessage } from "../../store/useChatStore";

// Renders text and turns [[cite:...]] tokens into clickable chips that open the provision drawer.
export function MessageBubble({ message }: { message: ChatMessage }) {
  const openCitation = useCitationDrawer((s) => s.open);
  const isUser = message.role === "user";
  return (
    <div className={isUser ? "flex justify-end" : "flex justify-start"}>
      <div
        className={
          isUser
            ? "max-w-[85%] rounded-2xl rounded-br-sm bg-stone-900 px-4 py-2 text-white"
            : "max-w-[90%] rounded-2xl rounded-bl-sm border border-stone-200 bg-white px-4 py-3 text-stone-900"
        }
      >
        <p className="whitespace-pre-wrap leading-7">
          {splitCitations(message.content).map((seg, i) =>
            seg.kind === "text" ? (
              <span key={i}>{seg.text}</span>
            ) : (
              <CitePill key={i} onClick={() => openCitation(seg.slug, seg.anchor)} title={`Open ${seg.label}`}>
                {seg.label}
              </CitePill>
            ),
          )}
        </p>
        {message.sources && message.sources.length > 0 && (
          <div className="mt-3 flex flex-wrap gap-1 border-t border-stone-100 pt-2">
            <span className="mr-1 text-xs text-stone-500">Sources:</span>
            {message.sources.map((s) => (
              <CitePill key={s.provision_id} onClick={() => openCitation(s.law_slug, s.anchor_id)}>
                {s.label}
              </CitePill>
            ))}
          </div>
        )}
        {message.error && <p className="mt-2 text-sm text-amber-800">{message.error}</p>}
      </div>
    </div>
  );
}
