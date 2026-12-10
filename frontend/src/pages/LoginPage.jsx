import { useState } from "react";
import { Lock, Mail, ShieldAlert, UserCheck } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";

const DEMO_ACCOUNTS = [
  { role: "Admin", email: "admin@rescuenet.ai", desc: "Full access & dispatch approvals" },
  { role: "Supplier", email: "supplier@rescuenet.ai", desc: "Depot inventory & stock alerts" },
  { role: "Relief Worker", email: "worker@rescuenet.ai", desc: "Submit requests & track routes" },
];

export function LoginPage({ onSwitchToRegister }) {
  const { login } = useAuth();
  const { addToast } = useToast();
  const [email, setEmail] = useState("admin@rescuenet.ai");
  const [password, setPassword] = useState("rescue123");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const user = await login(email, password);
      addToast(`Signed in as ${user.name} (${user.role})`);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const quickLogin = async (demoEmail) => {
    setEmail(demoEmail);
    setPassword("rescue123");
    setError("");
    setSubmitting(true);
    try {
      const user = await login(demoEmail, "rescue123");
      addToast(`Signed in as ${user.name} (${user.role})`);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-navy-950 flex items-center justify-center p-4">
      <div className="w-full max-w-4xl grid md:grid-cols-2 rounded-3xl overflow-hidden shadow-2xl border border-navy-700/80 bg-navy-900">
        {/* Left branding panel */}
        <div className="p-8 sm:p-10 bg-gradient-to-br from-navy-800 via-navy-900 to-navy-950 flex flex-col justify-between border-b md:border-b-0 md:border-r border-navy-700/70">
          <div>
            <div className="flex items-center gap-3">
              <div className="h-12 w-12 rounded-2xl bg-gradient-to-br from-red-500 to-orange-500 flex items-center justify-center shadow-lg shadow-red-500/30">
                <ShieldAlert className="h-7 w-7 text-white" />
              </div>
              <div>
                <h1 className="text-2xl font-extrabold text-white">
                  RescueNet <span className="text-orange-400">AI</span>
                </h1>
                <p className="text-xs text-sky-300 font-medium">
                  AI-Powered Emergency & Supply Command
                </p>
              </div>
            </div>

            <p className="mt-6 text-sm text-slate-300 leading-relaxed">
              Coordinating 6 specialized AI agents for live weather risk monitoring,
              smart supply allocation, hazard-aware routing, and emergency relief dispatch.
            </p>
          </div>

          <div className="mt-8">
            <p className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-3 flex items-center gap-1.5">
              <UserCheck className="h-3.5 w-3.5 text-orange-400" />
              1-Click Demo Role Access (Password: rescue123)
            </p>
            <div className="space-y-2">
              {DEMO_ACCOUNTS.map((acc) => (
                <button
                  key={acc.role}
                  type="button"
                  disabled={submitting}
                  onClick={() => quickLogin(acc.email)}
                  className="w-full text-left px-3.5 py-2.5 rounded-xl bg-navy-950/70 hover:bg-navy-800 border border-navy-700 hover:border-orange-500/50 transition flex items-center justify-between gap-2"
                >
                  <div>
                    <p className="text-xs font-bold text-white">{acc.role}</p>
                    <p className="text-[11px] text-slate-400">{acc.desc}</p>
                  </div>
                  <span className="text-[11px] font-semibold text-orange-400">
                    Sign in →
                  </span>
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Right login form */}
        <div className="p-8 sm:p-10 bg-white text-navy-950 flex flex-col justify-center">
          <h2 className="text-2xl font-extrabold text-navy-950">Welcome Back</h2>
          <p className="mt-1 text-sm text-slate-500">
            Sign in to access your role-based operations console.
          </p>

          {error && (
            <div className="mt-4 rounded-xl bg-red-50 border border-red-200 px-3.5 py-2.5 text-xs font-medium text-red-700">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                Email Address
              </label>
              <div className="relative">
                <Mail className="h-4 w-4 text-slate-400 absolute left-3.5 top-3" />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-navy-700"
                  placeholder="you@rescuenet.ai"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                Password
              </label>
              <div className="relative">
                <Lock className="h-4 w-4 text-slate-400 absolute left-3.5 top-3" />
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-navy-700"
                  placeholder="••••••••"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full py-2.5 rounded-xl bg-navy-900 hover:bg-navy-800 text-white font-semibold text-sm shadow-lg transition disabled:opacity-60"
            >
              {submitting ? "Signing in..." : "Sign In to RescueNet AI"}
            </button>
          </form>

          <p className="mt-6 text-center text-xs text-slate-500">
            Need a new operator account?{" "}
            <button
              type="button"
              onClick={onSwitchToRegister}
              className="font-bold text-orange-600 hover:underline"
            >
              Register here
            </button>
          </p>
        </div>
      </div>
    </div>
  );
}
