
import { useEffect, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import {
  Bot,
  Send,
  User,
  Plus,
  MessageSquare,
  Loader2,
  Video,
  ChevronDown,
} from "lucide-react";
import { apiRequest } from "../services/api";
import type { Video as VideoRecord } from "../types";

interface ChatResponse {
  video_id: string;
  conversation_id: string;
  question: string;
  answer: string;
}

interface Message {
  role: "user" | "assistant";
  content: string;
}

const welcomeMessage =
  "Hello. I'm Surveillance Intelligence. Select a processed video and I can answer questions about its footage using timestamped observations and detected events. What would you like to investigate?";

export default function Assistant() {
  const { videoId } = useParams<{ videoId: string }>();
  const navigate = useNavigate();

  const [videos, setVideos] = useState<VideoRecord[]>([]);
  const [videosLoading, setVideosLoading] = useState(true);
  const [selectedVideoId, setSelectedVideoId] = useState(videoId ?? "");

  const [messages, setMessages] = useState<Message[]>([
    { role: "assistant", content: welcomeMessage },
  ]);

  const [conversationId, setConversationId] = useState<string | null>(null);
  const [question, setQuestion] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const bottomRef = useRef<HTMLDivElement | null>(null);
  const inputRef = useRef<HTMLTextAreaElement | null>(null);

  const selectedVideo = videos.find(
    (video) => video.id === selectedVideoId,
  );

  const completedVideos = videos.filter(
    (video) => video.processing_status === "completed",
  );

  useEffect(() => {
    async function loadVideos() {
      try {
        setVideosLoading(true);
        const data = await apiRequest<VideoRecord[]>("/videos/");
        setVideos(data);

        if (videoId) {
          const matchingVideo = data.find(
            (video) =>
              video.id === videoId &&
              video.processing_status === "completed",
          );

          if (!matchingVideo) {
            setError("The selected video was not found or has not finished processing.");
          }
        }
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : "Unable to load the video library.",
        );
      } finally {
        setVideosLoading(false);
      }
    }

    loadVideos();
  }, []);

  useEffect(() => {
    setSelectedVideoId(videoId ?? "");
    setMessages([{ role: "assistant", content: welcomeMessage }]);
    setConversationId(null);
    setQuestion("");
    setError(null);
  }, [videoId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, sending]);

  function selectVideo(id: string) {
    if (sending) return;

    setSelectedVideoId(id);

    if (id) {
      navigate(`/videos/${id}/assistant`);
    } else {
      navigate("/assistant");
    }
  }

  async function sendMessage(text = question) {
    const trimmed = text.trim();

    if (!trimmed || sending || !selectedVideoId) return;

    setMessages((previous) => [
      ...previous,
      { role: "user", content: trimmed },
    ]);

    setQuestion("");
    setSending(true);
    setError(null);

    try {
      const data = await apiRequest<ChatResponse>(
        `/videos/${selectedVideoId}/ask`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            question: trimmed,
            conversation_id: conversationId,
          }),
        },
      );

      setConversationId(data.conversation_id);

      setMessages((previous) => [
        ...previous,
        { role: "assistant", content: data.answer },
      ]);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to get a response. Please try again.",
      );
    } finally {
      setSending(false);
      inputRef.current?.focus();
    }
  }

  function startNewConversation() {
    if (!selectedVideoId) return;

    setConversationId(null);
    setMessages([
      {
        role: "assistant",
        content:
          "New investigation started. Ask me anything about the selected video's processed surveillance footage.",
      },
    ]);
    setError(null);
    setQuestion("");
  }

  const suggestions = [
    "Summarize the main activities in this video.",
    "What vehicles or people were observed?",
    "What events were detected?",
    "Were any events classified as concerning?",
  ];

  return (
    <div className="flex h-screen min-h-[600px] flex-col">
      <header className="flex flex-wrap items-center justify-between gap-4 border-b border-[#D8D0B9] bg-paper px-8 py-5">
        <div>
          <p className="mb-1 font-mono text-[10px] tracking-[0.2em] text-olive">
            SURVEILLANCE INTELLIGENCE / AI AGENT
          </p>

          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center border border-[#A9B59B] bg-[#E8EDDF]">
              <Bot size={21} className="text-olive-dark" />
            </div>

            <div>
              <h1 className="text-lg font-semibold">AI Intelligence</h1>
              <p className="text-xs text-muted">
                Evidence-grounded surveillance assistant
              </p>
            </div>
          </div>
        </div>

        <button
          onClick={startNewConversation}
          disabled={sending || !selectedVideoId}
          className="flex items-center gap-2 border border-[#D8D0B9] bg-cream px-4 py-2.5 text-xs font-medium transition-colors hover:border-olive disabled:opacity-50"
        >
          <Plus size={15} />
          New investigation
        </button>
      </header>

      {/* Video selection */}
      <section className="border-b border-[#D8D0B9] bg-[#EDE8D9] px-8 py-4">
        <div className="mx-auto max-w-4xl">
          <label
            htmlFor="assistant-video"
            className="mb-2 flex items-center gap-2 font-mono text-[10px] tracking-wider text-olive-dark"
          >
            <Video size={14} />
            SELECT VIDEO TO INVESTIGATE
          </label>

          <div className="relative">
            <select
              id="assistant-video"
              value={selectedVideoId}
              onChange={(event) => selectVideo(event.target.value)}
              disabled={videosLoading || sending}
              className="w-full appearance-none border border-[#D8D0B9] bg-[#FAF8F1] px-4 py-3 pr-10 text-sm outline-none focus:border-olive disabled:opacity-50"
            >
              <option value="">
                {videosLoading
                  ? "Loading video library..."
                  : "Select a processed video"}
              </option>

              {completedVideos.map((video) => (
                <option key={video.id} value={video.id}>
                  {video.filename} — {video.id.slice(0, 8)}
                </option>
              ))}
            </select>

            <ChevronDown
              size={16}
              className="pointer-events-none absolute right-4 top-1/2 -translate-y-1/2 text-muted"
            />
          </div>

          {selectedVideo && (
            <p className="mt-2 font-mono text-[10px] text-muted">
              ACTIVE SOURCE: {selectedVideo.filename} ·{" "}
              {selectedVideo.duration_seconds.toFixed(1)} SECONDS
            </p>
          )}
        </div>
      </section>

      {/* Agent status */}
      <div className="flex flex-wrap items-center gap-x-6 gap-y-2 border-b border-[#D8D0B9] bg-paper px-8 py-3">
        <div className="flex items-center gap-2">
          <span
            className={`h-2 w-2 ${
              selectedVideo ? "bg-olive" : "bg-[#C8AD69]"
            }`}
          />
          <span className="font-mono text-[10px] tracking-wider text-olive-dark">
            {selectedVideo ? "AGENT READY" : "AWAITING VIDEO SELECTION"}
          </span>
        </div>

        <span className="font-mono text-[10px] text-muted">
          SOURCE: PROCESSED VIDEO DATABASE
        </span>

        {selectedVideo && (
          <span className="font-mono text-[10px] text-muted">
            VIDEO: {selectedVideo.id.slice(0, 8).toUpperCase()}
          </span>
        )}
      </div>

      {/* Chat messages */}
      <main className="flex-1 overflow-y-auto px-4 py-8 md:px-8">
        <div className="mx-auto max-w-4xl space-y-6">
          {messages.map((message, index) => {
            const isUser = message.role === "user";

            return (
              <div
                key={index}
                className={`flex gap-3 ${
                  isUser ? "justify-end" : "justify-start"
                }`}
              >
                {!isUser && (
                  <div className="flex h-9 w-9 shrink-0 items-center justify-center border border-[#A9B59B] bg-[#E8EDDF]">
                    <Bot size={18} className="text-olive-dark" />
                  </div>
                )}

                <div
                  className={`max-w-[85%] border p-4 md:max-w-[75%] ${
                    isUser
                      ? "border-[#68775A] bg-[#68775A] text-[#FAF8F1]"
                      : "border-[#D8D0B9] bg-paper text-[#302F28]"
                  }`}
                >
                  <p className="mb-2 font-mono text-[9px] tracking-wider opacity-65">
                    {isUser ? "YOU" : "SURVEILLANCE INTELLIGENCE"}
                  </p>

                  <p className="whitespace-pre-wrap text-sm leading-7">
                    {message.content}
                  </p>
                </div>

                {isUser && (
                  <div className="flex h-9 w-9 shrink-0 items-center justify-center border border-[#D8D0B9] bg-[#EDE8D9]">
                    <User size={17} className="text-[#625F52]" />
                  </div>
                )}
              </div>
            );
          })}

          {sending && (
            <div className="flex items-center gap-3">
              <div className="flex h-9 w-9 items-center justify-center border border-[#A9B59B] bg-[#E8EDDF]">
                <Bot size={18} className="text-olive-dark" />
              </div>

              <div className="flex items-center gap-2 border border-[#D8D0B9] bg-paper px-4 py-3 text-sm text-muted">
                <Loader2 size={15} className="animate-spin" />
                Analyzing surveillance evidence...
              </div>
            </div>
          )}

          {error && (
            <div className="border border-[#C98E83] bg-[#F5E3DF] p-3 text-sm text-[#963F32]">
              {error}
            </div>
          )}

          <div ref={bottomRef} />
        </div>
      </main>

      {/* Input and suggestions */}
      <footer className="border-t border-[#D8D0B9] bg-paper px-4 py-5 md:px-8">
        <div className="mx-auto max-w-4xl">
          {messages.length === 1 && selectedVideoId && (
            <div className="mb-5">
              <p className="mb-3 font-mono text-[10px] tracking-wider text-muted">
                SUGGESTED INVESTIGATION QUERIES
              </p>

              <div className="flex flex-wrap gap-2">
                {suggestions.map((suggestion) => (
                  <button
                    key={suggestion}
                    onClick={() => sendMessage(suggestion)}
                    disabled={sending}
                    className="border border-[#D8D0B9] bg-cream px-3 py-2 text-left text-xs text-[#625F52] transition-colors hover:border-olive hover:text-olive-dark disabled:opacity-50"
                  >
                    <MessageSquare size={12} className="mr-2 inline" />
                    {suggestion}
                  </button>
                ))}
              </div>
            </div>
          )}

          {!selectedVideoId && (
            <p className="mb-4 text-center text-sm text-muted">
              Select a processed video above to start your investigation.
            </p>
          )}

          <form
            onSubmit={(event) => {
              event.preventDefault();
              sendMessage();
            }}
            className="flex items-end gap-3 border border-[#D8D0B9] bg-[#FAF8F1] p-3 focus-within:border-olive"
          >
            <textarea
              ref={inputRef}
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter" && !event.shiftKey) {
                  event.preventDefault();
                  sendMessage();
                }
              }}
              placeholder={
                selectedVideoId
                  ? "Ask a question about this surveillance footage..."
                  : "Select a video before asking a question..."
              }
              rows={2}
              disabled={sending || !selectedVideoId}
              className="max-h-32 min-h-[48px] flex-1 resize-y bg-transparent px-2 py-2 text-sm outline-none placeholder:text-muted disabled:opacity-50"
            />

            <button
              type="submit"
              disabled={!question.trim() || sending || !selectedVideoId}
              className="flex h-11 w-11 shrink-0 items-center justify-center bg-olive text-white transition-colors hover:bg-olive-dark disabled:cursor-not-allowed disabled:opacity-40"
              aria-label="Send message"
            >
              <Send size={17} />
            </button>
          </form>

          <p className="mt-3 text-center font-mono text-[9px] text-muted">
            RESPONSES ARE GENERATED FROM STORED OBSERVATIONS AND EVENTS.
            UNSUPPORTED DETAILS WILL NOT BE ASSUMED.
          </p>
        </div>
      </footer>
    </div>
  );
}
