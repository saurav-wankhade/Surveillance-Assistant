
import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { Crosshair, Loader2, LockKeyhole, User } from "lucide-react";

import { useAuth } from "../context/AuthContext";

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();

  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setIsSubmitting(true);

    try {
      await login(username, password);
      navigate("/", { replace: true });
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to sign in. Please try again.",
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-[#F4F0E5] px-4 py-10">
      <div className="w-full max-w-md border border-[#D8D0B9] bg-[#EDE8D9]">
        <div className="border-b border-[#D8D0B9] px-8 py-8">
          <div className="mb-6 flex items-center gap-3">
            <div className="flex h-12 w-12 items-center justify-center bg-[#68775A] text-[#FAF8F1]">
              <Crosshair size={26} />
            </div>

            <div>
              <h1 className="font-mono text-base font-bold tracking-tight text-[#302F28]">
                SURVEILLANCE
              </h1>
              <p className="font-mono text-[10px] tracking-[0.15em] text-[#858477]">
                INTELLIGENCE SYSTEM
              </p>
            </div>
          </div>

          <p className="font-mono text-[10px] tracking-[0.2em] text-[#858477]">
            SECURE ACCESS
          </p>
          <h2 className="mt-2 text-2xl font-semibold text-[#302F28]">
            Administrator Login
          </h2>
          <p className="mt-2 text-sm text-[#858477]">
            Sign in to access the surveillance intelligence workspace.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-5 px-8 py-8">
          <div>
            <label
              htmlFor="username"
              className="mb-2 block font-mono text-xs tracking-wider text-[#625F52]"
            >
              USERNAME
            </label>

            <div className="flex items-center border border-[#D8D0B9] bg-[#F4F0E5] px-3">
              <User size={17} className="text-[#858477]" />
              <input
                id="username"
                type="text"
                autoComplete="username"
                required
                value={username}
                onChange={(event) => setUsername(event.target.value)}
                placeholder="Enter administrator username"
                className="w-full bg-transparent px-3 py-3 text-sm text-[#302F28] outline-none placeholder:text-[#A29B88]"
              />
            </div>
          </div>

          <div>
            <label
              htmlFor="password"
              className="mb-2 block font-mono text-xs tracking-wider text-[#625F52]"
            >
              PASSWORD
            </label>

            <div className="flex items-center border border-[#D8D0B9] bg-[#F4F0E5] px-3">
              <LockKeyhole size={17} className="text-[#858477]" />
              <input
                id="password"
                type="password"
                autoComplete="current-password"
                required
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                placeholder="Enter your password"
                className="w-full bg-transparent px-3 py-3 text-sm text-[#302F28] outline-none placeholder:text-[#A29B88]"
              />
            </div>
          </div>

          {error && (
            <div
              role="alert"
              className="border border-red-300 bg-red-50 px-3 py-3 text-sm text-red-700"
            >
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={isSubmitting}
            className="flex w-full items-center justify-center gap-2 bg-[#68775A] px-4 py-3 text-sm font-medium text-[#FAF8F1] transition-colors hover:bg-[#566449] disabled:cursor-not-allowed disabled:opacity-60"
          >
            {isSubmitting ? (
              <>
                <Loader2 size={17} className="animate-spin" />
                Signing in...
              </>
            ) : (
              "Sign in"
            )}
          </button>

          <p className="text-center font-mono text-[9px] tracking-wider text-[#A29B88]">
            AUTHORIZED PERSONNEL ONLY
          </p>
        </form>
      </div>
    </main>
  );
}
