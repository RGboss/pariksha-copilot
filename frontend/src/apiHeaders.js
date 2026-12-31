export const EXAM_OPTIONS = [
  'SEBI Grade A (IT Stream)',
  'SBI SCO (Deputy Manager IT)',
  'IBPS SO (IT Officer Scale-I)',
  'IBPS PO (Probationary Officer)',
  'RBI Grade B (General/DEPR)',
  'UPSC CSE 2027 (IAS/IPS)',
  'SSC CGL (Tier 1 & 2)',
  'Railways RRB NTPC',
  'GATE CSE / IT',
  'NABARD Grade A Officer',
  'Custom / State PSC'
];

export const DEFAULT_SELECTED_EXAMS = ['SEBI Grade A (IT Stream)'];
export const SELECTED_EXAMS_STORAGE_KEY = 'gov_exam_selected_exams';
export const GEMINI_API_KEY_STORAGE_KEY = 'gov_exam_gemini_api_key';
export const API_KEY_MODE_STORAGE_KEY = 'gov_exam_api_key_mode';

export const getStoredGeminiApiKey = () => {
  try {
    return (localStorage.getItem(GEMINI_API_KEY_STORAGE_KEY) || '').trim();
  } catch (e) {
    return '';
  }
};

export const getStoredApiKeyMode = () => {
  try {
    return localStorage.getItem(API_KEY_MODE_STORAGE_KEY) === 'byok' ? 'byok' : 'cloud';
  } catch (e) {
    return 'cloud';
  }
};

export const getGeminiApiHeaders = () => {
  const mode = getStoredApiKeyMode();
  const key = getStoredGeminiApiKey();
  if (mode === 'byok' && key) {
    return { 'X-Gemini-Api-Key': key };
  }
  return {};
};

export const normalizeExamSelection = (exams) => {
  const list = Array.isArray(exams) ? exams : [];
  const cleaned = [];
  list.forEach((item) => {
    const value = typeof item === 'string' ? item.trim() : '';
    if (value && !cleaned.includes(value)) cleaned.push(value);
  });
  return cleaned;
};

export const getStoredSelectedExams = () => {
  try {
    const raw = localStorage.getItem(SELECTED_EXAMS_STORAGE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw);
      const cleaned = normalizeExamSelection(parsed);
      if (cleaned.length) return cleaned;
    }
  } catch (e) {}
  return [...DEFAULT_SELECTED_EXAMS];
};

export const saveSelectedExamsToStorage = (exams) => {
  const cleaned = normalizeExamSelection(exams);
  const finalExams = cleaned.length ? cleaned : [...DEFAULT_SELECTED_EXAMS];
  try {
    localStorage.setItem(SELECTED_EXAMS_STORAGE_KEY, JSON.stringify(finalExams));
  } catch (e) {}
  return finalExams;
};
