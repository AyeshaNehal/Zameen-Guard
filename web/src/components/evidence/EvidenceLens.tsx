import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  ChevronLeft,
  ChevronRight,
  FileText,
  RotateCcw,
  ZoomIn,
  ZoomOut,
} from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { useLanguage } from '../../hooks/useLanguage';
import { api } from '../../lib/api';
import type { DocumentRecord, EvidenceRef, Finding } from '../../types/api';

interface EvidenceLensProps {
  caseId: string;
  documents: DocumentRecord[];
  findings: Finding[];
  activeFinding: Finding | null;
  activeEvidence?: EvidenceRef | null;
  onSelectFinding?: (finding: Finding) => void;
}

export const EvidenceLens: React.FC<EvidenceLensProps> = ({
  caseId,
  documents,
  findings,
  activeFinding,
  activeEvidence,
  onSelectFinding,
}) => {
  const { t } = useTranslation();
  const { lang } = useLanguage();

  const targetEvidence: EvidenceRef | null =
    activeEvidence || activeFinding?.evidence?.[0] || null;

  const [selectedDocId, setSelectedDocId] = useState<string>(
    () => targetEvidence?.doc_id || documents[0]?.doc_id || ''
  );
  const [zoom, setZoom] = useState(1);
  const [pan, setPan] = useState({ x: 0, y: 0 });
  const [pulseKey, setPulseKey] = useState(0);
  const [imgLoaded, setImgLoaded] = useState(false);

  const dragging = useRef(false);
  const dragStart = useRef({ x: 0, y: 0, panX: 0, panY: 0 });

  // Focus & animate pan/zoom whenever active finding or evidence changes
  useEffect(() => {
    if (targetEvidence?.doc_id) {
      setSelectedDocId(targetEvidence.doc_id);
    }
    if (targetEvidence?.bbox) {
      const [x0, y0, x1, y1] = targetEvidence.bbox;
      const cx = (x0 + x1) / 2;
      const cy = (y0 + y1) / 2;
      const targetZoom = 1.45;
      // Offset in percentage-like pixel shift relative to center (0.5, 0.5)
      setZoom(targetZoom);
      setPan({
        x: Math.round((0.5 - cx) * 260),
        y: Math.round((0.5 - cy) * 340),
      });
      setPulseKey((k) => k + 1);
    } else {
      setZoom(1);
      setPan({ x: 0, y: 0 });
    }
  }, [targetEvidence?.doc_id, targetEvidence?.field, activeFinding?.id]);

  const currentDoc = useMemo(
    () => documents.find((d) => d.doc_id === selectedDocId) || documents[0],
    [documents, selectedDocId]
  );

  // Highlight boxes matching the currently displayed document
  const highlightBoxes = useMemo(() => {
    if (!currentDoc) return [];
    const refs: EvidenceRef[] = [];
    if (activeEvidence && activeEvidence.doc_id === currentDoc.doc_id) {
      refs.push(activeEvidence);
    } else if (activeFinding) {
      for (const ev of activeFinding.evidence) {
        if (ev.doc_id === currentDoc.doc_id) refs.push(ev);
      }
    }
    return refs;
  }, [activeFinding, activeEvidence, currentDoc]);

  const currentFindingIdx = activeFinding
    ? findings.findIndex((f) => f.id === activeFinding.id)
    : -1;

  const stepFinding = (delta: number) => {
    if (!findings.length || !onSelectFinding) return;
    const nextIdx =
      currentFindingIdx < 0
        ? 0
        : (currentFindingIdx + delta + findings.length) % findings.length;
    onSelectFinding(findings[nextIdx]);
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLDivElement>) => {
    if (e.key === '+' || e.key === '=') {
      e.preventDefault();
      setZoom((z) => Math.min(2.6, +(z + 0.25).toFixed(2)));
    } else if (e.key === '-') {
      e.preventDefault();
      setZoom((z) => Math.max(0.8, +(z - 0.25).toFixed(2)));
    } else if (e.key === '0') {
      setZoom(1);
      setPan({ x: 0, y: 0 });
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setPan((p) => ({ ...p, y: p.y + 32 }));
    } else if (e.key === 'ArrowDown') {
      e.preventDefault();
      setPan((p) => ({ ...p, y: p.y - 32 }));
    } else if (e.key === 'ArrowLeft') {
      e.preventDefault();
      setPan((p) => ({ ...p, x: p.x + 32 }));
    } else if (e.key === 'ArrowRight') {
      e.preventDefault();
      setPan((p) => ({ ...p, x: p.x - 32 }));
    }
  };

  const onPointerDown = (e: React.PointerEvent<HTMLDivElement>) => {
    dragging.current = true;
    dragStart.current = { x: e.clientX, y: e.clientY, panX: pan.x, panY: pan.y };
    e.currentTarget.setPointerCapture(e.pointerId);
  };

  const onPointerMove = (e: React.PointerEvent<HTMLDivElement>) => {
    if (!dragging.current) return;
    setPan({
      x: dragStart.current.panX + (e.clientX - dragStart.current.x),
      y: dragStart.current.panY + (e.clientY - dragStart.current.y),
    });
  };

  const onPointerUp = () => {
    dragging.current = false;
  };

  const docLabels: Record<string, string> = {
    fard: t('upload.fard'),
    registry: t('upload.registry'),
    cnic: t('upload.cnic'),
  };

  return (
    <div className="bg-surface border border-border rounded-md flex flex-col overflow-hidden">
      {/* Header toolbar */}
      <div className="px-4 py-3 border-b border-border flex flex-wrap items-center justify-between gap-2 bg-bg/50">
        <div className="flex items-center gap-2 min-w-0">
          <FileText className="w-4 h-4 text-primary shrink-0" aria-hidden="true" />
          <h2 className="text-sm font-semibold text-ink truncate">
            {t('evidence.title')}
            {currentDoc ? ` · ${docLabels[currentDoc.type] || currentDoc.type}` : ''}
          </h2>
        </div>

        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={() => setZoom((z) => Math.max(0.8, +(z - 0.25).toFixed(2)))}
            aria-label={t('evidence.zoomOut')}
            className="min-w-[36px] min-h-[36px] inline-flex items-center justify-center rounded border border-border bg-surface text-ink hover:bg-primary-tint/50"
          >
            <ZoomOut className="w-4 h-4" />
          </button>
          <span className="mono text-xs text-muted w-11 text-center">
            {Math.round(zoom * 100)}%
          </span>
          <button
            type="button"
            onClick={() => setZoom((z) => Math.min(2.6, +(z + 0.25).toFixed(2)))}
            aria-label={t('evidence.zoomIn')}
            className="min-w-[36px] min-h-[36px] inline-flex items-center justify-center rounded border border-border bg-surface text-ink hover:bg-primary-tint/50"
          >
            <ZoomIn className="w-4 h-4" />
          </button>
          <button
            type="button"
            onClick={() => {
              setZoom(1);
              setPan({ x: 0, y: 0 });
            }}
            aria-label={t('evidence.resetView')}
            className="min-w-[36px] min-h-[36px] inline-flex items-center justify-center rounded border border-border bg-surface text-ink hover:bg-primary-tint/50"
          >
            <RotateCcw className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Document Viewport — ALWAYS dir="ltr" so document image never mirrors in Urdu RTL */}
      <div
        dir="ltr"
        tabIndex={0}
        onKeyDown={handleKeyDown}
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={onPointerUp}
        onPointerCancel={onPointerUp}
        aria-label={`${t('evidence.title')} viewer. ${t('evidence.keyboardTip')}`}
        className="relative h-[360px] sm:h-[440px] lg:h-[500px] bg-bg overflow-hidden cursor-grab active:cursor-grabbing select-none flex items-center justify-center border-b border-border"
      >
        {currentDoc ? (
          <div
            className="relative transition-transform duration-250 ease-in-out"
            style={{
              transform: `translate(${pan.x}px, ${pan.y}px) scale(${zoom})`,
              transformOrigin: 'center center',
            }}
          >
            {!imgLoaded && (
              <div className="w-[320px] h-[420px] animate-pulse bg-border/60 rounded" />
            )}
            <img
              src={api.documentImageUrl(caseId, currentDoc.doc_id)}
              alt={`${currentDoc.type} document`}
              draggable={false}
              onLoad={() => setImgLoaded(true)}
              className={`max-h-[440px] w-auto object-contain border border-border rounded-sm bg-white ${
                imgLoaded ? 'block' : 'hidden'
              }`}
            />

            {/* Normalized bounding box highlights */}
            {imgLoaded &&
              highlightBoxes.map((ref, idx) => {
                if (!ref.bbox) return null;
                const [x0, y0, x1, y1] = ref.bbox;
                return (
                  <div
                    key={`${pulseKey}-${ref.field}-${idx}`}
                    className="absolute pointer-events-none rounded-sm border-2 border-[#B54708] bg-evidence/35 evidence-pulse"
                    style={{
                      left: `${x0 * 100}%`,
                      top: `${y0 * 100}%`,
                      width: `${Math.max(4, (x1 - x0) * 100)}%`,
                      height: `${Math.max(3, (y1 - y0) * 100)}%`,
                    }}
                  >
                    <span className="absolute -top-6 left-0 px-1.5 py-0.5 rounded bg-[#14201B] text-white text-[10px] font-semibold whitespace-nowrap shadow">
                      {ref.label || ref.field}
                    </span>
                  </div>
                );
              })}
          </div>
        ) : (
          <p className="text-sm text-muted px-4 text-center">{t('evidence.selectPrompt')}</p>
        )}
      </div>

      {/* Active Finding Explanation & Document Switcher */}
      <div className="p-4 space-y-3 bg-surface">
        {activeFinding ? (
          <div className="rounded-md bg-bg border border-border p-3 space-y-1">
            <div className="flex items-center justify-between gap-2">
              <span className="text-xs font-semibold text-primary">
                {activeFinding.rule} · {t(`result.severity.${activeFinding.severity}`)}
              </span>
              {targetEvidence?.confidence != null && (
                <span className="mono text-xs text-muted">
                  {t('evidence.readingConfidence', {
                    pct: Math.round(targetEvidence.confidence * 100),
                  })}
                </span>
              )}
            </div>
            <p className="text-sm font-semibold text-ink">
              {lang === 'ur' ? activeFinding.title_ur : activeFinding.title}
            </p>
            <p className="text-xs sm:text-sm text-muted leading-relaxed">
              {lang === 'ur' ? activeFinding.message_ur : activeFinding.message}
            </p>
            {targetEvidence && !targetEvidence.bbox && (
              <p className="text-xs text-major pt-1">
                {t('evidence.noRegionFallback')}{' '}
                <strong className="mono">{targetEvidence.excerpt || targetEvidence.field}</strong>
              </p>
            )}
          </div>
        ) : (
          <p className="text-sm text-muted">{t('evidence.selectPrompt')}</p>
        )}

        <div className="flex flex-wrap items-center justify-between gap-2">
          {/* Document tabs */}
          <div className="flex flex-wrap gap-1.5" role="tablist" aria-label="Documents">
            {documents.map((doc) => {
              const selected = doc.doc_id === currentDoc?.doc_id;
              return (
                <button
                  key={doc.doc_id}
                  type="button"
                  role="tab"
                  aria-selected={selected}
                  onClick={() => {
                    setSelectedDocId(doc.doc_id);
                    setZoom(1);
                    setPan({ x: 0, y: 0 });
                  }}
                  className={`min-h-[36px] px-3 rounded-full text-xs font-medium transition-colors border ${
                    selected
                      ? 'bg-primary text-primary-on border-primary'
                      : 'bg-bg text-ink border-border hover:bg-primary-tint/60'
                  }`}
                >
                  {docLabels[doc.type] || doc.type}
                </button>
              );
            })}
          </div>

          {/* Next / Previous finding controls */}
          {findings.length > 1 && onSelectFinding && (
            <div className="flex items-center gap-1.5">
              <button
                type="button"
                onClick={() => stepFinding(-1)}
                className="min-h-[36px] px-2.5 rounded-md border border-border bg-bg text-xs font-medium text-ink hover:bg-primary-tint/50 inline-flex items-center gap-1"
              >
                <ChevronLeft className="w-4 h-4 rtl:rotate-180" />
                {t('evidence.prevFinding')}
              </button>
              <button
                type="button"
                onClick={() => stepFinding(1)}
                className="min-h-[36px] px-2.5 rounded-md bg-primary text-primary-on text-xs font-medium hover:bg-primary-strong inline-flex items-center gap-1"
              >
                {t('evidence.nextFinding')}
                <ChevronRight className="w-4 h-4 rtl:rotate-180" />
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
