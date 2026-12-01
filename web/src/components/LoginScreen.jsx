import { useState } from "react";
import { supabase } from "../api/supabaseClient";

// Écran de connexion — affiché par AuthGate.jsx tant qu'aucune session
// Supabase n'existe (portail d'accès simple, Phase 9, voir CLAUDE.md
// section Auth). Email/mot de passe + "Continuer avec Google", mêmes 3
// appels que la version mobile (mobile/lib/features/auth/login_screen.dart).
export default function LoginScreen() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [isSignUp, setIsSignUp] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [infoMessage, setInfoMessage] = useState(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState(null);

  async function submitEmailPassword(e) {
    e.preventDefault();
    if (!email || !password) {
      setErrorMessage("Email et mot de passe requis.");
      return;
    }
    setIsSubmitting(true);
    setErrorMessage(null);
    const { error } = isSignUp
      ? await supabase.auth.signUp({ email, password })
      : await supabase.auth.signInWithPassword({ email, password });
    if (error) setErrorMessage(error.message);
    setIsSubmitting(false);
    // Pas de navigation manuelle ici : AuthGate re-rend automatiquement dès
    // que supabase.auth.onAuthStateChange voit la nouvelle session.
  }

  async function resetPassword() {
    setErrorMessage(null);
    setInfoMessage(null);
    if (!email) {
      setErrorMessage("Saisissez votre email pour recevoir un lien de réinitialisation.");
      return;
    }
    const { error } = await supabase.auth.resetPasswordForEmail(email, { redirectTo: window.location.origin });
    if (error) setErrorMessage(error.message);
    else setInfoMessage("Si ce compte existe, un email vient d'être envoyé.");
  }

  async function signInWithGoogle() {
    setErrorMessage(null);
    const { error } = await supabase.auth.signInWithOAuth({
      provider: "google",
      // Revenir sur l'origine où l'appli est ouverte (localhost en dev, le site
      // Render en production) — sinon Supabase renvoie vers son "Site URL".
      // Cette origine doit figurer dans Supabase → Auth → Redirect URLs.
      options: { redirectTo: window.location.origin },
    });
    if (error) setErrorMessage(error.message);
  }

  const ink = "#0f1626";
  const field = "w-full px-4 py-3 rounded-xl border text-[15px] outline-none bg-white";
  const fieldStyle = { borderColor: "#e3e0d6", color: ink };
  return (
    <div className="gd-screen flex flex-col md:flex-row">
      <section
        className="md:w-1/2 flex flex-col justify-center px-8 py-10 md:px-[6vw] text-white"
        style={{ background: "linear-gradient(180deg, #2c3f6e 0%, #17203a 55%, #0f1626 100%)" }}
      >
        <div className="display font-bold text-[30px] tracking-tight mb-5">
          George<span style={{ color: "#7fa4f0" }}>.</span>
        </div>
        <h1 className="display text-[19px] md:text-[22px] leading-snug max-w-[420px] mb-8" style={{ color: "#dbe5fb" }}>
          George transforme le bruit des marchés en décisions lisibles, justifiées et laissées à votre jugement.
        </h1>
        <div
          aria-hidden="true"
          className="hidden md:block w-[250px] rounded-[26px] p-3 border-[3px]"
          style={{ background: "#f6f4ee", borderColor: "#0b1020", color: ink }}
        >
          <div className="text-[10px] mb-2" style={{ color: "#6b7280" }}>Exemple illustratif</div>
          <div className="rounded-lg p-3 bg-white border" style={{ borderColor: "#e3e0d6" }}>
            <div className="text-[12px] font-semibold">Cassure haussière</div>
            <div className="text-[10px] mb-2" style={{ color: "#6b7280" }}>Valeur fictive · CAC 40</div>
            <div className="flex justify-between text-[10px]"><span>Confiance</span><b>72 %</b></div>
            <div className="h-1.5 rounded-full mt-1 mb-2" style={{ background: "#e3e0d6" }}>
              <div className="h-1.5 rounded-full" style={{ width: "72%", background: "#4d7fe0" }} />
            </div>
            <div className="text-[10px]" style={{ color: "#6b7280" }}>Proposition, à vous de décider.</div>
          </div>
        </div>
      </section>

      <section className="md:w-1/2 flex items-center justify-center px-6 py-10" style={{ background: "#f6f4ee" }}>
        <form onSubmit={submitEmailPassword} className="w-full max-w-[390px]">
          <div className="flex p-1 rounded-xl mb-8" role="tablist" style={{ background: "#e4ebf8" }}>
            {[[true, "Créer un compte"], [false, "J'ai déjà un compte"]].map(([mode, label]) => (
              <button
                key={label}
                type="button"
                role="tab"
                aria-selected={isSignUp === mode}
                onClick={() => setIsSignUp(mode)}
                className="flex-1 py-2.5 rounded-lg text-[14px] font-semibold"
                style={isSignUp === mode ? { background: "#fff", color: ink, boxShadow: "0 1px 3px rgba(0,0,0,.12)" } : { color: "#2c3f6e" }}
              >
                {label}
              </button>
            ))}
          </div>

          <label htmlFor="login-email" className="block text-[14px] font-semibold mb-1.5" style={{ color: ink }}>
            E-mail
          </label>
          <input
            id="login-email"
            type="email"
            autoComplete="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className={`${field} mb-5`}
            style={fieldStyle}
          />

          <label htmlFor="login-password" className="block text-[14px] font-semibold mb-1.5" style={{ color: ink }}>
            Mot de passe
          </label>
          <div className="relative">
            <input
              id="login-password"
              type={showPassword ? "text" : "password"}
              autoComplete={isSignUp ? "new-password" : "current-password"}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className={`${field} pr-12`}
              style={fieldStyle}
            />
            <button
              type="button"
              onClick={() => setShowPassword((v) => !v)}
              aria-label={showPassword ? "Masquer le mot de passe" : "Afficher le mot de passe"}
              className="absolute right-3 top-1/2 -translate-y-1/2 text-[12px] font-semibold"
              style={{ color: "#2c3f6e" }}
            >
              {showPassword ? "Masquer" : "Afficher"}
            </button>
          </div>
          {!isSignUp && (
            <div className="text-right mt-2">
              <button type="button" onClick={resetPassword} className="text-[13px] underline" style={{ color: "#2c3f6e" }}>
                Mot de passe oublié ?
              </button>
            </div>
          )}

          {errorMessage && (
            <div role="alert" className="text-[13px] mt-3" style={{ color: "#b42318" }}>{errorMessage}</div>
          )}
          {infoMessage && (
            <div role="status" className="text-[13px] mt-3" style={{ color: "#2c3f6e" }}>{infoMessage}</div>
          )}

          <button
            type="submit"
            disabled={isSubmitting}
            className="w-full py-3.5 rounded-xl font-semibold text-[16px] mt-5 text-white"
            style={{ background: "#2c3f6e", opacity: isSubmitting ? 0.7 : 1 }}
          >
            {isSubmitting ? "…" : isSignUp ? "S'inscrire" : "Se connecter"}
          </button>

          <div className="flex items-center gap-3 my-5 text-[13px]" style={{ color: "#6b7280" }}>
            <div className="flex-1 border-t" style={{ borderColor: "#e3e0d6" }} />
            ou
            <div className="flex-1 border-t" style={{ borderColor: "#e3e0d6" }} />
          </div>

          <button
            type="button"
            onClick={signInWithGoogle}
            className="w-full py-3.5 rounded-xl font-semibold text-[16px] border bg-white"
            style={{ borderColor: "#e3e0d6", color: ink }}
          >
            Continuer avec Google
          </button>
        </form>
      </section>
    </div>
  );
}
