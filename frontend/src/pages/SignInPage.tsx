import React, { useEffect, useState } from "react";
import {
  Shield,
  Lock,
  Mail,
  Eye,
  EyeOff,
  ArrowRight,
  CheckCircle2,
  AlertTriangle,
  Info,
  Play,
  ArrowLeft,
  Key,
} from "lucide-react";
import { BrandLogo } from "../components/ui/BrandLogo";
import { Button, Card, Input } from "../components/ui";
import { api } from "../services/api";

interface SignInPageProps {
  onSuccess: (user: any, token: string) => void;
  onBackToLanding: () => void;
  initialRole?: "admin" | "user";
}

export const SignInPage: React.FC<SignInPageProps> = ({
  onSuccess,
  onBackToLanding,
  initialRole,
}) => {
  const [email, setEmail] = useState<string>("");
  const [password, setPassword] = useState<string>("");
  const [showPassword, setShowPassword] = useState<boolean>(false);
  const [rememberMe, setRememberMe] = useState<boolean>(true);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  // Demo accounts config from backend
  const [demoConfig, setDemoConfig] = useState<{ demo_mode: boolean; accounts: any[] } | null>(null);

  useEffect(() => {
    api.getDemoConfig().then((cfg) => {
      setDemoConfig(cfg);
      if (initialRole === "admin" && cfg.demo_mode) {
        setEmail("admin@authlineage.org");
        setPassword("AuthLineageAdmin2026!");
      } else if (initialRole === "user" && cfg.demo_mode) {
        setEmail("user@authlineage.org");
        setPassword("AuthLineageUser2026!");
      }
    }).catch(() => {
      // Default fallback if offline
      if (initialRole === "admin") {
        setEmail("admin@authlineage.org");
        setPassword("AuthLineageAdmin2026!");
      } else if (initialRole === "user") {
        setEmail("user@authlineage.org");
        setPassword("AuthLineageUser2026!");
      }
    });
  }, [initialRole]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email || !password) {
      setError("Please provide both email and password.");
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const res = await api.loginUser({ email, password });
      if (res && res.token) {
        if (rememberMe) {
          localStorage.setItem("authlineage_token", res.token);
          localStorage.setItem("authlineage_user", JSON.stringify(res.user));
        } else {
          sessionStorage.setItem("authlineage_token", res.token);
          sessionStorage.setItem("authlineage_user", JSON.stringify(res.user));
        }
        onSuccess(res.user, res.token);
      } else {
        throw new Error("No authentication token returned by server.");
      }
    } catch (err: any) {
      setError(err?.message || "Invalid credentials. Please verify your login details.");
    } finally {
      setLoading(false);
    }
  };

  const handleFillDemo = (demoEmail: string, demoPw: string) => {
    setEmail(demoEmail);
    setPassword(demoPw);
    setError(null);
  };

  return (
    <div className="min-h-screen bg-slate-100 flex flex-col justify-center py-12 sm:px-6 lg:px-8 selection:bg-indigo-500 selection:text-white">
      <div className="sm:mx-auto sm:w-full sm:max-w-md">
        <button
          onClick={onBackToLanding}
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-500 hover:text-slate-800 transition-colors mb-6 ml-2"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Overview</span>
        </button>

        <div className="flex justify-center mb-4">
          <BrandLogo size="lg" variant="full" />
        </div>
        <h2 className="text-center text-2xl font-black text-slate-900 tracking-tight">
          Sign In to AuthLineage
        </h2>
        <p className="mt-1.5 text-center text-xs text-slate-600">
          Differential Authorization Intelligence Platform
        </p>
      </div>

      <div className="mt-8 sm:mx-auto sm:w-full sm:max-w-md px-4 sm:px-0">
        <Card className="bg-white p-8 shadow-xl border border-slate-200 rounded-2xl">
          {error && (
            <div className="mb-6 p-3.5 rounded-lg bg-rose-50 border border-rose-200 flex items-start gap-3">
              <AlertTriangle className="w-4 h-4 text-rose-600 flex-shrink-0 mt-0.5" />
              <div className="text-xs text-rose-700 leading-relaxed font-medium">
                {error}
              </div>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-5">
            <div>
              <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-1.5">
                Email Address
              </label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-slate-400">
                  <Mail className="w-4 h-4" />
                </div>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="analyst@enterprise.io"
                  className="w-full pl-9 pr-3 py-2.5 text-sm bg-white border border-slate-300 rounded-lg text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 transition-all"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-1.5">
                Password
              </label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-slate-400">
                  <Lock className="w-4 h-4" />
                </div>
                <input
                  type={showPassword ? "text" : "password"}
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••••••"
                  className="w-full pl-9 pr-10 py-2.5 text-sm bg-white border border-slate-300 rounded-lg text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 transition-all"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute inset-y-0 right-0 pr-3 flex items-center text-slate-400 hover:text-slate-600 transition-colors"
                >
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            <div className="flex items-center justify-between text-xs">
              <label className="flex items-center gap-2 cursor-pointer text-slate-600">
                <input
                  type="checkbox"
                  checked={rememberMe}
                  onChange={(e) => setRememberMe(e.target.checked)}
                  className="rounded border-slate-300 text-indigo-600 focus:ring-indigo-500 h-4 w-4"
                />
                <span>Remember session</span>
              </label>
              <span className="text-slate-400 text-[11px]">PBKDF2-HMAC-SHA256</span>
            </div>

            <Button
              type="submit"
              disabled={loading}
              className="w-full py-2.5 bg-indigo-600 hover:bg-indigo-700 text-white font-bold text-sm shadow-md transition-all flex items-center justify-center gap-2"
            >
              {loading ? (
                <>
                  <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                  <span>Verifying Credentials...</span>
                </>
              ) : (
                <>
                  <span>Sign In</span>
                  <ArrowRight className="w-4 h-4" />
                </>
              )}
            </Button>
          </form>

          {/* Quick Demo Access Section */}
          {demoConfig?.demo_mode !== false && (
            <div className="mt-8 pt-6 border-t border-slate-200">
              <div className="flex items-center justify-between mb-3">
                <span className="text-xs font-bold text-slate-700 uppercase tracking-wider flex items-center gap-1.5">
                  <Play className="w-3.5 h-3.5 text-indigo-600 fill-indigo-600" />
                  Quick Demo Access
                </span>
                <span className="text-[10px] font-mono text-emerald-600 bg-emerald-50 px-2 py-0.5 rounded border border-emerald-200">
                  DEMO_MODE=ON
                </span>
              </div>

              <div className="grid grid-cols-2 gap-2.5">
                <button
                  type="button"
                  onClick={() => handleFillDemo("admin@authlineage.org", "AuthLineageAdmin2026!")}
                  className="p-3 rounded-lg border border-indigo-200 bg-indigo-50/50 hover:bg-indigo-100/60 text-left transition-all group"
                >
                  <div className="text-xs font-bold text-indigo-900 flex items-center justify-between">
                    <span>Admin</span>
                    <Key className="w-3 h-3 text-indigo-500 group-hover:scale-110 transition-transform" />
                  </div>
                  <div className="text-[11px] text-slate-500 truncate mt-0.5">admin@authlineage.org</div>
                  <div className="text-[10px] text-indigo-600 mt-1 font-medium">Full Access & DR</div>
                </button>

                <button
                  type="button"
                  onClick={() => handleFillDemo("user@authlineage.org", "AuthLineageUser2026!")}
                  className="p-3 rounded-lg border border-slate-200 bg-slate-50 hover:bg-slate-100 text-left transition-all group"
                >
                  <div className="text-xs font-bold text-slate-900 flex items-center justify-between">
                    <span>Analyst</span>
                    <Key className="w-3 h-3 text-slate-400 group-hover:scale-110 transition-transform" />
                  </div>
                  <div className="text-[11px] text-slate-500 truncate mt-0.5">user@authlineage.org</div>
                  <div className="text-[10px] text-slate-600 mt-1 font-medium">Standard Research</div>
                </button>
              </div>

              <p className="text-[10px] text-slate-500 mt-3 leading-relaxed">
                Clicking either role auto-populates the credentials. In production, demo mode is disabled by setting <code className="font-mono text-slate-700 bg-slate-100 px-1 py-0.5 rounded">DEMO_MODE=false</code>.
              </p>
            </div>
          )}
        </Card>

        <p className="mt-6 text-center text-xs text-slate-500">
          AuthLineage v1.0.0-rc1 • Released under Apache License 2.0
        </p>
      </div>
    </div>
  );
};

export default SignInPage;
