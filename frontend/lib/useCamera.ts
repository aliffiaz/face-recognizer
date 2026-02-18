"use client";
import { useState, useRef, useCallback, useEffect } from "react";

export type CameraState = "idle" | "requesting" | "streaming" | "captured" | "error";

interface UseCameraReturn {
  videoRef: React.RefObject<HTMLVideoElement>;
  canvasRef: React.RefObject<HTMLCanvasElement>;
  state: CameraState;
  error: string | null;
  capturedImage: string | null;   // base64 data URL
  capturedBlob: Blob | null;
  startCamera: () => Promise<void>;
  stopCamera: () => void;
  capture: () => void;
  retake: () => void;
  selectFile: (file: File) => void;
}

export function useCamera(): UseCameraReturn {
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const streamRef = useRef<MediaStream | null>(null);

  const [state, setState] = useState<CameraState>("idle");
  const [error, setError] = useState<string | null>(null);
  const [capturedImage, setCapturedImage] = useState<string | null>(null);
  const [capturedBlob, setCapturedBlob] = useState<Blob | null>(null);

  const stopCamera = useCallback(() => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
  }, []);

  const startCamera = useCallback(async () => {
    setState("requesting");
    setError(null);

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: {
          width: { ideal: 1280 },
          height: { ideal: 720 },
          facingMode: "user",
        },
      });

      streamRef.current = stream;

      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }

      setState("streaming");
    } catch (err: unknown) {
      const msg =
        err instanceof DOMException
          ? err.name === "NotAllowedError"
            ? "Camera permission denied. Please allow camera access."
            : err.name === "NotFoundError"
            ? "No camera found on this device."
            : err.message
          : "Failed to access camera.";

      setError(msg);
      setState("error");
    }
  }, []);

  const capture = useCallback(() => {
    if (!videoRef.current || !canvasRef.current) return;

    const video = videoRef.current;
    const canvas = canvasRef.current;

    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;

    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    // Mirror the image (front camera)
    ctx.translate(canvas.width, 0);
    ctx.scale(-1, 1);
    ctx.drawImage(video, 0, 0);
    ctx.setTransform(1, 0, 0, 1, 0, 0);

    const dataUrl = canvas.toDataURL("image/jpeg", 0.92);
    setCapturedImage(dataUrl);

    canvas.toBlob(
      (blob) => {
        if (blob) setCapturedBlob(blob);
      },
      "image/jpeg",
      0.92
    );

    stopCamera();
    setState("captured");
  }, [stopCamera]);

  const retake = useCallback(() => {
    setCapturedImage(null);
    setCapturedBlob(null);
    setState("idle");
  }, []);

  const selectFile = useCallback((file: File) => {
    const url = URL.createObjectURL(file);
    setCapturedImage(url);
    setCapturedBlob(file);
    setState("captured");
  }, []);

  // Cleanup on unmount
  useEffect(() => {
    return () => stopCamera();
  }, [stopCamera]);

  return {
    videoRef,
    canvasRef,
    state,
    error,
    capturedImage,
    capturedBlob,
    startCamera,
    stopCamera,
    capture,
    retake,
    selectFile,
  };
}
