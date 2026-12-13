import { AlertTriangle, BookOpen, FileText, UploadCloud, X } from 'lucide-react';
import { useRef, useState } from 'react';
import type { ChangeEvent, DragEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import { AppShell } from '../components/AppShell';
import { Button } from '../components/Button';
import { Card } from '../components/Card';
import { ProgressBar } from '../components/ProgressBar';
import { ApiError, demoLoad, upload } from '../lib/api';

const MAX_SIZE_BYTES = 20 * 1024 * 1024;

type UploadErrorKind = 'not-pdf' | 'too-large' | 'no-text' | 'generic' | null;

export function UploadPage() {
  const navigate = useNavigate();
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [subject, setSubject] = useState('');
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [loadingDemo, setLoadingDemo] = useState(false);
  const [dragActive, setDragActive] = useState(false);
  const [errorKind, setErrorKind] = useState<UploadErrorKind>(null);
  const [errorMessage, setErrorMessage] = useState('');

  function validateAndSelect(file: File | null) {
    if (!file) return;
    setErrorKind(null);
    setErrorMessage('');

    const isPdf = file.type === 'application/pdf' || file.name.toLowerCase().endsWith('.pdf');
    if (!isPdf) {
      setSelectedFile(null);
      setErrorKind('not-pdf');
      setErrorMessage('Only PDF files are allowed. Please choose a .pdf document.');
      return;
    }

    if (file.size > MAX_SIZE_BYTES) {
      setSelectedFile(null);
      setErrorKind('too-large');
      setErrorMessage('This file is over 20 MB. Please upload a smaller chapter PDF.');
      return;
    }

    if (file.size < 200) {
      setSelectedFile(null);
      setErrorKind('no-text');
      setErrorMessage('This PDF has no readable text. Please upload a text-based PDF.');
      return;
    }

    setSelectedFile(file);
  }

  function handleFileChange(e: ChangeEvent<HTMLInputElement>) {
    validateAndSelect(e.target.files?.[0] ?? null);
    e.target.value = '';
  }

  function handleDrop(e: DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setDragActive(false);
    validateAndSelect(e.dataTransfer.files?.[0] ?? null);
  }

  async function handleUpload() {
    if (!selectedFile) return;
    setUploading(true);
    setUploadProgress(35);
    setErrorKind(null);
    setErrorMessage('');

    const timer = window.setInterval(() => {
      setUploadProgress((prev) => (prev < 88 ? prev + 12 : prev));
    }, 150);

    try {
      const res = await upload(selectedFile, subject);
      setUploadProgress(100);
      navigate(`/processing/${res.document_id}`);
    } catch (err) {
      if (err instanceof ApiError) {
        const lower = err.message.toLowerCase();
        if (lower.includes('text')) {
          setErrorKind('no-text');
        } else if (lower.includes('large') || lower.includes('20')) {
          setErrorKind('too-large');
        } else if (err.code === 'INVALID_FILE') {
          setErrorKind('not-pdf');
        } else {
          setErrorKind('generic');
        }
        setErrorMessage(err.message);
      } else {
        setErrorKind('generic');
        setErrorMessage('Upload failed. Please try again.');
      }
    } finally {
      window.clearInterval(timer);
      setUploading(false);
    }
  }

  async function handleDemoLoad() {
    setLoadingDemo(true);
    setErrorKind(null);
    setErrorMessage('');
    try {
      const res = await demoLoad();
      navigate(`/processing/${res.document_id}`);
    } catch (err) {
      setErrorKind('generic');
      setErrorMessage(
        err instanceof ApiError ? err.message : 'Could not load the demo chapter.'
      );
    } finally {
      setLoadingDemo(false);
    }
  }

  function formatBytes(bytes: number): string {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  }

  return (
    <AppShell>
      <div className="p-4 sm:p-8 flex flex-col items-center justify-center min-h-[calc(100vh-4rem)]">
        <Card className="w-full max-w-[600px] p-6 sm:p-8 shadow-lg flex flex-col gap-6">
          <header className="flex flex-col gap-1">
            <h1 className="font-headline text-[24px] sm:text-[28px] leading-8 sm:leading-9 font-semibold">
              Upload your chapter
            </h1>
            <p className="text-[15px] leading-6 text-light-on-surface-muted dark:text-dark-on-surface-muted">
              PDF only, up to 20 MB. We&apos;ll extract the concepts, prerequisites, and diagnostic
              questions.
            </p>
          </header>

          {/* Drop Zone */}
          <div
            onDragOver={(e) => {
              e.preventDefault();
              setDragActive(true);
            }}
            onDragLeave={() => setDragActive(false)}
            onDrop={handleDrop}
            className={`border-2 border-dashed rounded-lg p-8 sm:p-10 bg-light-background dark:bg-dark-background flex flex-col items-center justify-center gap-3 text-center transition-colors duration-state-change ${
              dragActive
                ? 'border-accent-indigo bg-light-primary-tint/30 dark:bg-dark-primary-tint/30'
                : 'border-light-border dark:border-dark-border hover:border-accent-indigo'
            }`}
          >
            <div className="w-12 h-12 rounded-full bg-light-primary-tint dark:bg-dark-primary-tint text-light-on-primary-tint dark:text-dark-on-primary-tint flex items-center justify-center">
              <UploadCloud className="w-6 h-6" aria-hidden="true" />
            </div>
            <p className="text-[16px] leading-6 font-medium">Drag and drop your PDF here</p>
            <p className="text-[13px] leading-[18px] text-light-on-surface-muted dark:text-dark-on-surface-muted">
              Text-based PDFs only (no scanned images)
            </p>
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,application/pdf"
              onChange={handleFileChange}
              className="sr-only"
              aria-label="Choose a PDF file"
            />
            <Button
              variant="secondary"
              size="md"
              disabled={uploading}
              onClick={() => fileInputRef.current?.click()}
            >
              Browse Files
            </Button>
          </div>

          {/* Optional Subject Input */}
          <div className="flex flex-col gap-1.5">
            <label htmlFor="subject-input" className="text-[13px] leading-[18px] font-medium">
              Subject (optional)
            </label>
            <input
              id="subject-input"
              type="text"
              value={subject}
              disabled={uploading}
              onChange={(e) => setSubject(e.target.value)}
              placeholder="e.g. Physics, Calculus, Organic Chemistry"
              className="h-10 px-3 rounded-md border border-light-border dark:border-dark-border bg-light-background dark:bg-dark-background text-[15px] text-light-on-surface dark:text-dark-on-surface placeholder:text-light-on-surface-muted/70 dark:placeholder:text-dark-on-surface-muted/70 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-indigo"
            />
          </div>

          {/* Selected File */}
          {selectedFile && !uploading && (
            <div className="bg-light-background dark:bg-dark-background border border-light-border dark:border-dark-border rounded-md p-3.5 flex items-center justify-between gap-3">
              <div className="flex items-center gap-2.5 min-w-0">
                <FileText
                  className="w-5 h-5 text-light-on-primary-tint dark:text-dark-on-primary-tint shrink-0"
                  aria-hidden="true"
                />
                <div className="min-w-0">
                  <div className="text-[14px] font-medium truncate">{selectedFile.name}</div>
                  <div className="text-[12px] text-light-on-surface-muted dark:text-dark-on-surface-muted tabular-nums">
                    {formatBytes(selectedFile.size)}
                  </div>
                </div>
              </div>
              <Button
                variant="icon"
                size="sm"
                aria-label="Remove selected file"
                onClick={() => setSelectedFile(null)}
              >
                <X className="w-4 h-4" aria-hidden="true" />
              </Button>
            </div>
          )}

          {/* Uploading Progress */}
          {uploading && selectedFile && (
            <div className="bg-light-background dark:bg-dark-background border border-light-border dark:border-dark-border rounded-md p-4 flex flex-col gap-2">
              <div className="flex items-center justify-between gap-2 text-[13px]">
                <span className="font-medium truncate">{selectedFile.name}</span>
                <span className="tabular-nums text-light-on-surface-muted dark:text-dark-on-surface-muted">
                  {uploadProgress}%
                </span>
              </div>
              <ProgressBar value={uploadProgress} label="Uploading PDF" />
            </div>
          )}

          {/* Error Alert */}
          {errorKind && (
            <div
              role="alert"
              className="border border-weak/60 bg-weak/10 rounded-md p-3.5 flex items-start gap-2.5 text-light-weak dark:text-weak"
            >
              <AlertTriangle className="w-5 h-5 shrink-0 mt-0.5" aria-hidden="true" />
              <div className="flex-1 text-[14px] leading-5">{errorMessage}</div>
            </div>
          )}

          {/* Actions */}
          <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3 pt-2 border-t border-light-border dark:border-dark-border">
            <Button
              variant="secondary"
              size="md"
              loading={loadingDemo}
              disabled={uploading}
              onClick={handleDemoLoad}
            >
              <BookOpen className="w-4 h-4" aria-hidden="true" />
              Load demo chapter
            </Button>

            <Button
              variant="primary"
              size="md"
              loading={uploading}
              disabled={!selectedFile || loadingDemo}
              onClick={handleUpload}
            >
              Analyze Chapter
            </Button>
          </div>
        </Card>
      </div>
    </AppShell>
  );
}
