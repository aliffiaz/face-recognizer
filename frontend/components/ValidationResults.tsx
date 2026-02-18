"use client";
import { SelfieValidationResponse } from "@/lib/selfieApi";

type Status = "pass" | "fail" | "warning";

const statusConfig: Record<Status, { color: string; bg: string; icon: string; label: string }> = {
  pass: { color: "text-emerald-700", bg: "bg-emerald-50 border-emerald-200", icon: "✓", label: "Passed" },
  fail: { color: "text-red-700", bg: "bg-red-50 border-red-200", icon: "✗", label: "Failed" },
  warning: { color: "text-amber-700", bg: "bg-amber-50 border-amber-200", icon: "⚠", label: "Warning" },
};

function StatusBadge({ status }: { status: Status }) {
  const cfg = statusConfig[status];
  return (
    <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-semibold border ${cfg.bg} ${cfg.color}`}>
      <span>{cfg.icon}</span>
      {cfg.label}
    </span>
  );
}

function ScoreBar({ value, max = 1, color = "bg-emerald-500" }: { value: number; max?: number; color?: string }) {
  const pct = Math.min(100, (value / max) * 100);
  return (
    <div className="w-full bg-gray-100 rounded-full h-1.5 mt-1">
      <div className={`${color} h-1.5 rounded-full transition-all duration-500`} style={{ width: `${pct}%` }} />
    </div>
  );
}

function CheckRow({
  label,
  status,
  value,
  detail,
}: {
  label: string;
  status: Status;
  value?: string;
  detail?: string;
}) {
  const cfg = statusConfig[status];
  return (
    <div className={`rounded-lg border p-3 ${cfg.bg}`}>
      <div className="flex items-center justify-between">
        <span className="text-sm font-medium text-gray-800">{label}</span>
        <div className="flex items-center gap-2">
          {value && <span className="text-xs text-gray-500">{value}</span>}
          <StatusBadge status={status} />
        </div>
      </div>
      {detail && <p className={`mt-1 text-xs ${cfg.color}`}>{detail}</p>}
    </div>
  );
}

interface Props {
  result: SelfieValidationResponse;
}

export default function ValidationResults({ result }: Props) {
  const overallCfg = statusConfig[result.overall_status];

  return (
    <div className="w-full max-w-lg mx-auto space-y-4">
      {/* Overall Banner */}
      <div className={`rounded-xl border-2 p-4 ${overallCfg.bg}`}>
        <div className="flex items-center justify-between">
          <div>
            <p className="text-xs uppercase tracking-wider font-semibold text-gray-500 mb-0.5">
              Overall Result
            </p>
            <p className={`text-lg font-bold ${overallCfg.color}`}>{result.summary}</p>
          </div>
          <div
            className={`w-12 h-12 rounded-full flex items-center justify-center text-2xl font-bold border-2 ${overallCfg.bg} ${overallCfg.color}`}
          >
            {overallCfg.icon}
          </div>
        </div>
        <p className="text-xs text-gray-400 mt-2">
          Processed in {result.processing_time_ms.toFixed(0)}ms
        </p>
      </div>

      {/* Face Detection */}
      <div>
        <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-2">
          Face Detection
        </h3>
        <CheckRow
          label="Face Detected"
          status={result.face_detection.status}
          value={result.face_detection.detected ? `${(result.face_detection.confidence * 100).toFixed(1)}% confidence` : undefined}
          detail={result.face_detection.message}
        />
        {result.face_detection.detected && (
          <div className="mt-2 px-1">
            <div className="flex justify-between text-xs text-gray-500 mb-0.5">
              <span>Confidence</span>
              <span>{(result.face_detection.confidence * 100).toFixed(1)}%</span>
            </div>
            <ScoreBar
              value={result.face_detection.confidence}
              color={result.face_detection.confidence > 0.85 ? "bg-emerald-500" : "bg-amber-400"}
            />
          </div>
        )}
      </div>

      {/* Liveness */}
      <div>
        <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-2">
          Liveness
        </h3>
        <CheckRow
          label="Live Person"
          status={result.liveness.status}
          value={`${(result.liveness.confidence * 100).toFixed(1)}% confidence`}
          detail={result.liveness.message}
        />
        {result.liveness.spoofing_detected && (
          <p className="text-xs text-red-600 mt-1 pl-1">
            ⚠ Potential spoofing attempt detected
          </p>
        )}
      </div>

      {/* Quality */}
      <div>
        <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-2">
          Image Quality
        </h3>
        <div className="space-y-2">
          <CheckRow
            label="Sharpness (Blur)"
            status={result.quality.is_blurry ? "fail" : "pass"}
            value={`${result.quality.blur_score.toFixed(0)} score`}
            detail={result.quality.is_blurry ? "Image is too blurry" : "Sharpness is acceptable"}
          />
          <CheckRow
            label="Brightness"
            status={result.quality.brightness_ok ? "pass" : result.quality.brightness < 50 ? "fail" : "warning"}
            value={`${result.quality.brightness.toFixed(0)}/255`}
            detail={
              !result.quality.brightness_ok
                ? result.quality.brightness < 50
                  ? "Too dark"
                  : "Too bright / overexposed"
                : "Lighting is good"
            }
          />
          <CheckRow
            label="Face Size"
            status={result.quality.face_size_ok ? "pass" : "fail"}
            value={`${(result.quality.face_size_ratio * 100).toFixed(1)}% of frame`}
            detail={!result.quality.face_size_ok ? "Move closer to the camera" : "Face size is adequate"}
          />
          <CheckRow
            label="Head Angle"
            status={result.quality.head_angle_ok ? "pass" : "warning"}
            value={`${result.quality.head_angle.toFixed(1)}°`}
            detail={
              !result.quality.head_angle_ok
                ? "Please face the camera directly"
                : "Head position is straight"
            }
          />
        </div>
      </div>

      {/* Identity Match */}
      {result.identity_match && (
        <div>
          <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-2">
            Identity Match
          </h3>
          <CheckRow
            label="Identity Verification"
            status={result.identity_match.status}
            value={`${(result.identity_match.similarity_score * 100).toFixed(1)}% similarity`}
            detail={result.identity_match.message}
          />
          <div className="mt-2 px-1">
            <div className="flex justify-between text-xs text-gray-500 mb-0.5">
              <span>Similarity Score</span>
              <span>{(result.identity_match.similarity_score * 100).toFixed(1)}%</span>
            </div>
            <ScoreBar
              value={result.identity_match.similarity_score}
              color={result.identity_match.matched ? "bg-emerald-500" : "bg-red-400"}
            />
          </div>
        </div>
      )}
    </div>
  );
}
