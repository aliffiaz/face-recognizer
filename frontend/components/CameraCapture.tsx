"use client";
import { useRef } from "react";
import { CameraState } from "@/lib/useCamera";

interface Props {
  videoRef: React.RefObject<HTMLVideoElement>;
  canvasRef: React.RefObject<HTMLCanvasElement>;
  capturedImage: string | null;
  state: CameraState;
  error: string | null;
  onStart: () => void;
  onCapture: () => void;
  onRetake: () => void;
  onFileSelect: (file: File) => void;
}

export default function CameraCapture({
  videoRef,
  canvasRef,
  capturedImage,
  state,
  error,
  onStart,
  onCapture,
  onRetake,
  onFileSelect,
}: Props) {
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) onFileSelect(file);
  };

  return (
    <div className="w-full flex flex-col items-center gap-4">
      {/* Camera Viewport */}
      <div className="relative w-full max-w-sm aspect-[4/3] bg-gray-900 rounded-2xl overflow-hidden shadow-xl">
        {/* Live video */}
        <video
          ref={videoRef}
          className={`absolute inset-0 w-full h-full object-cover ${
            state === "streaming" ? "opacity-100" : "opacity-0"
          }`}
          style={{ transform: "scaleX(-1)" }}  // mirror
          muted
          playsInline
          autoPlay
        />

        {/* Captured image */}
        {capturedImage && (
          <img
            src={capturedImage}
            alt="Captured selfie"
            className="absolute inset-0 w-full h-full object-cover"
          />
        )}

        {/* Face oval guide overlay (shown while streaming) */}
        {state === "streaming" && (
          <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
            <svg
              viewBox="0 0 300 400"
              className="w-48 h-64"
              xmlns="http://www.w3.org/2000/svg"
            >
              {/* Dimmed background with oval cutout */}
              <defs>
                <mask id="oval-mask">
                  <rect width="300" height="400" fill="white" />
                  <ellipse cx="150" cy="195" rx="105" ry="130" fill="black" />
                </mask>
              </defs>
              <rect
                width="300"
                height="400"
                fill="rgba(0,0,0,0.45)"
                mask="url(#oval-mask)"
              />
              <ellipse
                cx="150"
                cy="195"
                rx="105"
                ry="130"
                fill="none"
                stroke="white"
                strokeWidth="2.5"
                strokeDasharray="10 5"
              />
            </svg>
          </div>
        )}

        {/* Idle / error states */}
        {state === "idle" && (
          <div className="absolute inset-0 flex flex-col items-center justify-center gap-3 text-gray-400">
            <svg className="w-16 h-16 opacity-40" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5}
                d="M15.75 6a3.75 3.75 0 11-7.5 0 3.75 3.75 0 017.5 0zM4.501 20.118a7.5 7.5 0 0114.998 0A17.933 17.933 0 0112 21.75c-2.676 0-5.216-.584-7.499-1.632z"
              />
            </svg>
            <p className="text-sm font-medium">Camera preview will appear here</p>
          </div>
        )}

        {state === "requesting" && (
          <div className="absolute inset-0 flex items-center justify-center">
            <div className="animate-spin w-8 h-8 border-2 border-white/30 border-t-white rounded-full" />
          </div>
        )}

        {state === "error" && (
          <div className="absolute inset-0 flex flex-col items-center justify-center gap-2 p-4 text-center">
            <span className="text-red-400 text-3xl">⚠</span>
            <p className="text-red-300 text-sm">{error}</p>
          </div>
        )}

        {/* Hidden canvas for capture */}
        <canvas ref={canvasRef} className="hidden" />
      </div>

      {/* Tip text */}
      {state === "streaming" && (
        <p className="text-xs text-gray-500 text-center">
          Position your face inside the oval. Look directly at the camera.
        </p>
      )}

      {/* Controls */}
      <div className="flex items-center gap-3">
        {state === "idle" || state === "error" ? (
          <>
            <button
              onClick={onStart}
              className="flex items-center gap-2 px-5 py-2.5 bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-semibold rounded-xl transition-colors shadow"
            >
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                  d="M6.827 6.175A2.31 2.31 0 015.186 7.23c-.38.054-.757.112-1.134.175C2.999 7.58 2.25 8.507 2.25 9.574V18a2.25 2.25 0 002.25 2.25h15A2.25 2.25 0 0021.75 18V9.574c0-1.067-.75-1.994-1.802-2.169a47.865 47.865 0 00-1.134-.175 2.31 2.31 0 01-1.64-1.055l-.822-1.316a2.192 2.192 0 00-1.736-1.039 48.774 48.774 0 00-5.232 0 2.192 2.192 0 00-1.736 1.039l-.821 1.316z"
                />
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                  d="M16.5 12.75a4.5 4.5 0 11-9 0 4.5 4.5 0 019 0zM18.75 10.5h.008v.008h-.008V10.5z"
                />
              </svg>
              Open Camera
            </button>
            <button
              onClick={() => fileInputRef.current?.click()}
              className="px-5 py-2.5 border border-gray-300 hover:bg-gray-50 text-gray-700 text-sm font-semibold rounded-xl transition-colors"
            >
              Upload Photo
            </button>
            <input
              ref={fileInputRef}
              type="file"
              accept="image/jpeg,image/png,image/webp"
              className="hidden"
              onChange={handleFileChange}
            />
          </>
        ) : state === "streaming" ? (
          <button
            onClick={onCapture}
            className="w-16 h-16 rounded-full bg-white border-4 border-indigo-500 hover:bg-indigo-50 transition-colors shadow-lg flex items-center justify-center"
            aria-label="Capture photo"
          >
            <div className="w-10 h-10 rounded-full bg-indigo-600" />
          </button>
        ) : state === "captured" ? (
          <button
            onClick={onRetake}
            className="px-5 py-2.5 border border-gray-300 hover:bg-gray-50 text-gray-700 text-sm font-semibold rounded-xl transition-colors"
          >
            ↩ Retake
          </button>
        ) : null}
      </div>
    </div>
  );
}
