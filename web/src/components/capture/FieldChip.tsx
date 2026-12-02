import React, { useState } from 'react';
import { AlertTriangle, Check, Edit3 } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import type { ExtractedField } from '../../types/api';

interface FieldChipProps {
  fieldKey: string;
  field: ExtractedField;
  confirmedValue?: string;
  onConfirm: (fieldKey: string, newValue: string) => void;
}

const PRETTY_LABELS: Record<string, string> = {
  owner_name: 'Owner Name',
  father_name: 'Father Name',
  district: 'District',
  mauza: 'Mauza',
  khewat: 'Khewat No.',
  khasra: 'Khasra No.',
  area: 'Area',
  mutation_no: 'Mutation No.',
  issue_date: 'Issue Date',
  registry_no: 'Registry No.',
  registry_date: 'Registry Date',
  seller_name: 'Seller Name',
  buyer_name: 'Buyer Name',
  sale_price: 'Sale Price',
  full_name: 'Full Name',
  cnic_number: 'CNIC Number',
  date_of_birth: 'Date of Birth',
  expiry_date: 'Expiry Date',
};

const MONO_FIELDS = new Set(['khewat', 'khasra', 'cnic_number', 'mutation_no', 'registry_no', 'issue_date', 'registry_date']);

export const FieldChip: React.FC<FieldChipProps> = ({
  fieldKey,
  field,
  confirmedValue,
  onConfirm,
}) => {
  const { t } = useTranslation();
  const displayVal = confirmedValue ?? field.value ?? 'Unknown';
  const isConfirmed = confirmedValue !== undefined && confirmedValue !== '';
  const isLow = !isConfirmed && field.confidence < 0.8;
  const pct = Math.round(field.confidence * 100);

  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(displayVal);

  const handleSave = () => {
    onConfirm(fieldKey, draft.trim() || displayVal);
    setEditing(false);
  };

  if (editing) {
    return (
      <div className="rounded-md border-2 border-primary bg-surface p-2.5 flex flex-wrap items-center gap-2 w-full sm:w-auto">
        <label className="text-xs font-semibold text-muted w-full">
          {PRETTY_LABELS[fieldKey] || fieldKey}
        </label>
        <input
          type="text"
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          className="min-h-[40px] px-2.5 py-1 rounded border border-border bg-bg text-sm text-ink flex-1 min-w-[160px]"
          autoFocus
        />
        <button
          type="button"
          onClick={handleSave}
          className="min-h-[40px] px-3 rounded bg-primary text-primary-on text-xs font-semibold inline-flex items-center gap-1"
        >
          <Check className="w-3.5 h-3.5" />
          OK
        </button>
      </div>
    );
  }

  return (
    <button
      type="button"
      onClick={() => {
        setDraft(displayVal);
        setEditing(true);
      }}
      className={`text-start rounded-md border px-3 py-2 min-h-[44px] inline-flex items-center gap-2.5 transition-colors ${
        isLow
          ? 'border-major bg-major/10 text-ink hover:bg-major/15'
          : isConfirmed
          ? 'border-ok/50 bg-ok/10 text-ink'
          : 'border-border bg-bg text-ink hover:border-primary/60'
      }`}
    >
      <div className="min-w-0">
        <div className="text-[11px] font-medium text-muted flex items-center gap-1.5">
          <span>{PRETTY_LABELS[fieldKey] || fieldKey}</span>
          <span>·</span>
          <span className={isLow ? 'text-major font-semibold' : isConfirmed ? 'text-ok font-semibold' : ''}>
            {isConfirmed ? t('upload.confirmed') : t('upload.confidence', { pct })}
          </span>
        </div>
        <div className={`text-sm font-semibold text-ink ${MONO_FIELDS.has(fieldKey) ? 'mono' : ''}`}>
          {displayVal}
        </div>
      </div>
      {isLow ? (
        <AlertTriangle className="w-4 h-4 text-major shrink-0" aria-hidden="true" />
      ) : isConfirmed ? (
        <Check className="w-4 h-4 text-ok shrink-0" aria-hidden="true" />
      ) : (
        <Edit3 className="w-3.5 h-3.5 text-muted shrink-0" aria-hidden="true" />
      )}
    </button>
  );
};
