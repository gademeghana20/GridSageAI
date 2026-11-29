// Authentication with Supabase Auth (email + password, demo account only - sign-up is disabled in Supabase).
// Config comes from build-time env vars (see web/.env.example). The anon key is a public key by design.
// If Supabase is not configured, auth is "off": the app stays usable for local development and the sign-in
// page says so. Note: sign-in protects the pages; the static data files themselves remain publicly fetchable.
import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { Navigate, useLocation } from "react-router-dom";
import { createClient, type Session, type SupabaseClient } from "@supabase/supabase-js";
import { Loading } from "../components/ui";

const URL_ = import.meta.env.VITE_SUPABASE_URL as string | undefined;
const KEY = import.meta.env.VITE_SUPABASE_ANON_KEY as string | undefined;
export const DEMO_EMAIL = (import.meta.env.VITE_DEMO_EMAIL as string | undefined) || "";
const DEMO_PASSWORD = (import.meta.env.VITE_DEMO_PASSWORD as string | undefined) || "";

const supabase: SupabaseClient | null = URL_ && KEY ? createClient(URL_, KEY) : null;
export const authConfigured = supabase !== null;
export const demoAvailable = authConfigured && !!DEMO_EMAIL && !!DEMO_PASSWORD;

interface AuthState {
  session: Session | null;
  loading: boolean;
  signIn: (email: string, password: string) => Promise<string | null>;
  signInDemo: () => Promise<string | null>;
  signOut: () => Promise<void>;
}
const Ctx = createContext<AuthState>({
  session: null, loading: false, signIn: async () => null, signInDemo: async () => null, signOut: async () => {},
});

function friendly(message: string) {
  if (/invalid login credentials/i.test(message)) return "Email or password is incorrect.";
  if (/email not confirmed/i.test(message)) return "This account has not been confirmed yet.";
  if (/fetch|network/i.test(message)) return "Could not reach the sign-in service. Please try again.";
  return "Sign-in failed. Please try again.";
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(null);
  const [loading, setLoading] = useState(authConfigured);

  useEffect(() => {
    if (!supabase) return;
    supabase.auth.getSession().then(({ data }) => { setSession(data.session); setLoading(false); });
    const { data } = supabase.auth.onAuthStateChange((_e, s) => setSession(s));
    return () => data.subscription.unsubscribe();
  }, []);

  const signIn = async (email: string, password: string) => {
    if (!supabase) return "Sign-in is not set up yet.";
    const { error } = await supabase.auth.signInWithPassword({ email: email.trim(), password });
    return error ? friendly(error.message) : null;
  };
  const signInDemo = () => signIn(DEMO_EMAIL, DEMO_PASSWORD);
  const signOut = async () => { if (supabase) await supabase.auth.signOut(); };

  return <Ctx.Provider value={{ session, loading, signIn, signInDemo, signOut }}>{children}</Ctx.Provider>;
}

export const useAuth = () => useContext(Ctx);

/** Route guard: when auth is configured, signed-out visitors are sent to the sign-in page. */
export function RequireAuth({ children }: { children: ReactNode }) {
  const { session, loading } = useAuth();
  const location = useLocation();
  if (!authConfigured) return <>{children}</>;
  if (loading) return <Loading />;
  if (!session) return <Navigate to="/" replace state={{ from: location.pathname }} />;
  return <>{children}</>;
}
