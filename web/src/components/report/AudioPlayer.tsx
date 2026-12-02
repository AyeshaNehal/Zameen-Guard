import React, { useEffect, useRef, useState } from 'react';
import { FileText, Pause, Play, Volume2 } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { api } from '../../lib/api';

interface AudioPlayerProps {
  caseId: string;
  language: 'ur' | 'en';
}

export const AudioPlayer: React.FC<AudioPlayerProps> = ({ caseId, language }) => {
  const { t } = useTranslation();
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const [playing, setPlaying] = useState(false);
  const [speakingBrowser, setSpeakingBrowser] = useState(false);
  const [speed, setSpeed] = useState(1);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const [showTranscript, setShowTranscript] = useState(true);
  const [transcript, setTranscript] = useState('');

  useEffect(() => {
    api
      .getTranscript(caseId, language)
      .then((res) => setTranscript(res.transcript))
      .catch(() => setTranscript(''));
    return () => {
      if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
        window.speechSynthesis.cancel();
      }
    };
  }, [caseId, language]);

  const togglePlay = () => {
    const el = audioRef.current;
    if (!el) return;
    if (playing) {
      el.pause();
      setPlaying(false);
    } else {
      el.playbackRate = speed;
      el.play().then(() => setPlaying(true)).catch(() => setPlaying(false));
    }
  };

  const toggleBrowserSpeech = () => {
    if (typeof window === 'undefined' || !('speechSynthesis' in window) || !transcript) return;
    if (speakingBrowser) {
      window.speechSynthesis.cancel();
      setSpeakingBrowser(false);
      return;
    }
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(transcript);
    utter.lang = language === 'ur' ? 'ur-PK' : 'en-US';
    utter.rate = speed;
    utter.onend = () => setSpeakingBrowser(false);
    utter.onerror = () => setSpeakingBrowser(false);
    setSpeakingBrowser(true);
    window.speechSynthesis.speak(utter);
  };

  const cycleSpeed = () => {
    const next = speed === 1 ? 1.25 : speed === 1.25 ? 0.85 : 1;
    setSpeed(next);
    if (audioRef.current) {
      audioRef.current.playbackRate = next;
    }
  };

  const fmt = (sec: number) => {
    if (!Number.isFinite(sec) || sec <= 0) return '0:00';
    const m = Math.floor(sec / 60);
    const s = Math.floor(sec % 60);
    return `${m}:${s.toString().padStart(2, '0')}`;
  };

  return (
    <div className="bg-surface border border-border rounded-md p-4 space-y-3">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h3 className="text-base font-semibold text-ink">{t('report.audioTitle')}</h3>
          <p className="text-xs text-muted mt-0.5">{t('report.audioSub')}</p>
        </div>
        <button
          type="button"
          onClick={cycleSpeed}
          className="mono text-xs px-2.5 py-1 rounded border border-border bg-bg text-ink min-h-[36px]"
          aria-label={`${t('report.speed')} ${speed}x`}
        >
          {speed}x
        </button>
      </div>

      {/* Native audio element — never autoplays */}
      <audio
        ref={audioRef}
        src={api.audioUrl(caseId, language)}
        preload="metadata"
        onTimeUpdate={(e) => setCurrentTime(e.currentTarget.currentTime)}
        onLoadedMetadata={(e) => setDuration(e.currentTarget.duration)}
        onEnded={() => setPlaying(false)}
      />

      <div className="flex flex-wrap items-center gap-3">
        <button
          type="button"
          onClick={togglePlay}
          aria-label={playing ? t('report.pause') : t('report.play')}
          className="min-w-[44px] min-h-[44px] rounded-full bg-primary text-primary-on hover:bg-primary-strong inline-flex items-center justify-center shrink-0"
        >
          {playing ? <Pause className="w-5 h-5" /> : <Play className="w-5 h-5 ms-0.5" />}
        </button>

        <div className="flex-1 min-w-[160px] flex items-center gap-2">
          <span className="mono text-xs text-muted w-9">{fmt(currentTime)}</span>
          <input
            type="range"
            min={0}
            max={duration || 100}
            step={0.1}
            value={currentTime}
            onChange={(e) => {
              const val = Number(e.target.value);
              setCurrentTime(val);
              if (audioRef.current) audioRef.current.currentTime = val;
            }}
            aria-label="Audio progress"
            className="w-full accent-[var(--primary)]"
          />
          <span className="mono text-xs text-muted w-9 text-end">{fmt(duration)}</span>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-2 pt-1">
        {typeof window !== 'undefined' && 'speechSynthesis' in window && (
          <button
            type="button"
            onClick={toggleBrowserSpeech}
            className="min-h-[40px] px-3 rounded-md border border-border bg-bg text-xs font-medium text-ink hover:bg-primary-tint/50 inline-flex items-center gap-1.5"
          >
            <Volume2 className="w-4 h-4 text-primary" />
            {speakingBrowser ? t('report.pause') : t('report.speakBrowser')}
          </button>
        )}

        <button
          type="button"
          onClick={() => setShowTranscript((v) => !v)}
          className="min-h-[40px] px-3 rounded-md border border-border bg-bg text-xs font-medium text-ink hover:bg-primary-tint/50 inline-flex items-center gap-1.5"
        >
          <FileText className="w-4 h-4 text-primary" />
          {showTranscript ? t('report.hideTranscript') : t('report.showTranscript')}
        </button>
      </div>

      {showTranscript && transcript && (
        <div
          dir={language === 'ur' ? 'rtl' : 'ltr'}
          className={`rounded-md bg-bg border border-border p-3.5 text-sm text-ink ${
            language === 'ur' ? 'font-urdu leading-[2]' : 'leading-relaxed'
          }`}
        >
          {transcript}
        </div>
      )}
    </div>
  );
};
