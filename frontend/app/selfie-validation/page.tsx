"use client";
import { useState } from "react";
import CameraCapture from "@/components/CameraCapture";
import ValidationResults from "@/components/ValidationResults";
import { useCamera } from "@/lib/useCamera";
import { validateSelfie, registerSelfie, SelfieValidationResponse } from "@/lib/selfieApi";

type Mode = "validate" | "register" | "match";
type StepState = "capture" | "processing" | "result" | "error";

export default function SelfieValidationPage() {
  const camera = useCamera();
  const [mode, setMode] = useState<Mode>("validate");
  const [step, setStep] = useState<StepState>("capture");
  const [result, setResult] = useState<SelfieValidationResponse | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [userId, setUserId] = useState("");
  const [checkIdentity, setCheckIdentity] = useState(false);
  const [registerSuccess, setRegisterSuccess] = useState<string | null>(null);

  const handleSubmit = async () => {
    if (!camera.capturedBlob) return;

    setStep("processing");
    setErrorMsg(null);
    setResult(null);
    setRegisterSuccess(null);

    try {
      if (mode === "validate") {
        const res = await validateSelfie(camera.capturedBlob, {
          checkIdentity,
          userId: checkIdentity ? userId : undefined,
        });
        setResult(res);
        setStep("result");
      } else if (mode === "register") {
        if (!userId.trim()) {
          setErrorMsg("Please enter a User ID before registering.");
          setStep("capture");
          return;
        }
        const res = await registerSelfie(camera.capturedBlob, userId.trim());
        setRegisterSuccess(res.message);
        setStep("result");
      } else {
        // match mode
        const res = await validateSelfie(camera.capturedBlob, {
          checkIdentity: true,
          userId: userId || undefined,
        });
        setResult(res);
        setStep("result");
      }
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : "Something went wrong.");
      setStep("error");
    }
  };

  const handleReset = () => {
    camera.retake();
    setResult(null);
    setErrorMsg(null);
    setRegisterSuccess(null);
    setStep("capture");
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-indigo-50 to-blue-50">
      {/* Header */}
      <header className="bg-white/80 backdrop-blur border-b border-gray-200 sticky top-0 z-10">
        <div className="max-w-2xl mx-auto px-4 py-4 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 bg-indigo-600 rounded-lg flex items-center justify-center">
              <svg className="w-5 h-5 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                  d="M7 11.5V14m0-2.5v-6a1.5 1.5 0 113 0m-3 6a1.5 1.5 0 00-3 0v2a7.5 7.5 0 0015 0v-5a1.5 1.5 0 00-3 0m-6-3V11m0-5.5v-1a1.5 1.5 0 013 0v1m0 0V11m0-5.5a1.5 1.5 0 013 0v3m0 0V11"
                />
              </svg>
            </div>
            <div>
              <h1 className="text-base font-bold text-gray-900">Selfie Validator</h1>
              <p className="text-xs text-gray-400">Powered by Pinecone + DeepFace</p>
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-2xl mx-auto px-4 py-8 space-y-6">
        {/* Mode Selector */}
        {step === "capture" && (
          <div className="bg-white rounded-2xl shadow-sm border border-gray-100 p-1.5 flex gap-1">
            {(["validate", "register", "match"] as Mode[]).map((m) => (
              <button
                key={m}
                onClick={() => setMode(m)}
                className={`flex-1 py-2 px-3 rounded-xl text-sm font-semibold capitalize transition-all ${
                  mode === m
                    ? "bg-indigo-600 text-white shadow-sm"
                    : "text-gray-500 hover:text-gray-700 hover:bg-gray-50"
                }`}
              >
                {m === "validate" ? "🔍 Validate" : m === "register" ? "📝 Register" : "🔎 Match"}
              </button>
            ))}
          </div>
        )}

        {/* Mode Description */}
        {step === "capture" && (
          <div className="text-sm text-gray-500 bg-white/60 rounded-xl p-3 border border-gray-100">
            {mode === "validate" && "Runs face detection, liveness check, and quality analysis on your selfie."}
            {mode === "register" && "Enroll your face — stores a biometric embedding in Pinecone for future matching."}
            {mode === "match" && "Compare your selfie against previously registered faces in Pinecone."}
          </div>
        )}

        {/* User ID Input (Register/Match) */}
        {step === "capture" && (mode === "register" || mode === "match" || checkIdentity) && (
          <div className="bg-white rounded-2xl shadow-sm border border-gray-100 p-4 space-y-3">
            <label className="block text-sm font-semibold text-gray-700">
              {mode === "register" ? "User ID (required)" : "User ID (optional — leave blank to search all)"}
            </label>
            <input
              type="text"
              value={userId}
              onChange={(e) => setUserId(e.target.value)}
              placeholder="e.g. user_abc123"
              className="w-full border border-gray-300 rounded-xl px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
        )}

        {/* Identity Check toggle (validate mode only) */}
        {step === "capture" && mode === "validate" && (
          <label className="flex items-center gap-3 bg-white rounded-2xl shadow-sm border border-gray-100 px-4 py-3 cursor-pointer select-none">
            <input
              type="checkbox"
              checked={checkIdentity}
              onChange={(e) => setCheckIdentity(e.target.checked)}
              className="w-4 h-4 accent-indigo-600"
            />
            <span className="text-sm text-gray-700 font-medium">
              Also run identity matching (Pinecone)
            </span>
          </label>
        )}

        {/* Camera */}
        {(step === "capture" || step === "processing") && (
          <div className="bg-white rounded-2xl shadow-sm border border-gray-100 p-5">
            <CameraCapture
              videoRef={camera.videoRef}
              canvasRef={camera.canvasRef}
              capturedImage={camera.capturedImage}
              state={camera.state}
              error={camera.error}
              onStart={camera.startCamera}
              onCapture={camera.capture}
              onRetake={camera.retake}
              onFileSelect={camera.selectFile}
            />

            {/* Submit Button */}
            {camera.state === "captured" && step === "capture" && (
              <div className="mt-4 flex justify-center">
                <button
                  onClick={handleSubmit}
                  className="px-8 py-3 bg-indigo-600 hover:bg-indigo-700 text-white font-semibold rounded-xl shadow transition-colors text-sm"
                >
                  {mode === "validate" ? "Validate Selfie" : mode === "register" ? "Register Face" : "Match Face"}
                </button>
              </div>
            )}
          </div>
        )}

        {/* Processing spinner */}
        {step === "processing" && (
          <div className="bg-white rounded-2xl shadow-sm border border-gray-100 p-8 flex flex-col items-center gap-3">
            <div className="animate-spin w-10 h-10 border-3 border-indigo-200 border-t-indigo-600 rounded-full" />
            <p className="text-sm text-gray-500 font-medium">Analyzing your selfie…</p>
            <p className="text-xs text-gray-400">Running face detection, liveness & quality checks</p>
          </div>
        )}

        {/* Results */}
        {step === "result" && result && (
          <div className="space-y-4">
            <ValidationResults result={result} />
            <button
              onClick={handleReset}
              className="w-full py-2.5 border border-gray-300 hover:bg-gray-50 text-gray-600 text-sm font-semibold rounded-xl transition-colors"
            >
              ↩ Try Again
            </button>
          </div>
        )}

        {/* Register success */}
        {step === "result" && registerSuccess && (
          <div className="space-y-4">
            <div className="bg-emerald-50 border border-emerald-200 rounded-2xl p-6 text-center">
              <div className="text-4xl mb-2">✓</div>
              <p className="text-emerald-800 font-semibold">{registerSuccess}</p>
              <p className="text-emerald-600 text-sm mt-1">
                Face embedding stored in Pinecone for user <strong>{userId}</strong>.
              </p>
            </div>
            <button
              onClick={handleReset}
              className="w-full py-2.5 border border-gray-300 hover:bg-gray-50 text-gray-600 text-sm font-semibold rounded-xl transition-colors"
            >
              ↩ Register Another
            </button>
          </div>
        )}

        {/* Error state */}
        {step === "error" && (
          <div className="space-y-4">
            <div className="bg-red-50 border border-red-200 rounded-2xl p-6 text-center">
              <div className="text-4xl mb-2">⚠</div>
              <p className="text-red-800 font-semibold">Validation Error</p>
              <p className="text-red-600 text-sm mt-1">{errorMsg}</p>
            </div>
            <button
              onClick={handleReset}
              className="w-full py-2.5 border border-gray-300 hover:bg-gray-50 text-gray-600 text-sm font-semibold rounded-xl transition-colors"
            >
              ↩ Try Again
            </button>
          </div>
        )}
      </main>
    </div>
  );
}
