"use client";

import { useState, useCallback, useRef } from "react";
import { Database, Info, Trash2 } from "lucide-react";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Progress } from "@/components/ui/progress";

const VALID_URL_PREFIX = /^https?:\/\/.+/;
const ALLOWED_FILE_TYPES = [".pdf", ".doc", ".docx", ".txt"];
const MAX_FILE_BYTES = 10 * 1024 * 1024; // 10MB

function isValidUrl(value: string): boolean {
  const trimmed = value.trim();
  return trimmed.length > 0 && VALID_URL_PREFIX.test(trimmed);
}

function isAllowedFile(file: File): boolean {
  const name = file.name.toLowerCase();
  return ALLOWED_FILE_TYPES.some((ext) => name.endsWith(ext));
}

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export type InjectDataPayload = { urls: string[]; files: File[] };

type InjectDataSourceModalProps = {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onSubmit?: (data: InjectDataPayload) => void;
};

type FileItem = { id: string; name: string; size: string; progress: number; file: File };

function runMockUploadProgress(
  id: string,
  setFiles: React.Dispatch<React.SetStateAction<FileItem[]>>,
  durationMs = 2500
) {
  const steps = 20;
  const stepMs = durationMs / steps;
  let step = 0;
  const interval = setInterval(() => {
    step += 1;
    const value = Math.min(100, Math.round((step / steps) * 100));
    setFiles((prev) =>
      prev.map((f) => (f.id === id ? { ...f, progress: value } : f))
    );
    if (step >= steps) clearInterval(interval);
  }, stepMs);
}

export function InjectDataSourceModal({ open, onOpenChange, onSubmit }: InjectDataSourceModalProps) {
  const [urlInput, setUrlInput] = useState("");
  const [urlError, setUrlError] = useState<string | null>(null);
  const [urls, setUrls] = useState<string[]>([]);
  const [files, setFiles] = useState<FileItem[]>([]);
  const [isDragging, setIsDragging] = useState(false);
  const [fileError, setFileError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const addUrl = () => {
    const u = urlInput.trim();
    setUrlError(null);
    if (!u) return;
    if (!VALID_URL_PREFIX.test(u)) {
      setUrlError("Please enter a valid URL (http:// or https://)");
      return;
    }
    if (urls.includes(u)) {
      setUrlError("This URL has already been added");
      return;
    }
    setUrls((prev) => [...prev, u]);
    setUrlInput("");
  };

  const removeUrl = (index: number) => {
    setUrls((prev) => prev.filter((_, i) => i !== index));
    setUrlError(null);
  };

  const addValidFiles = useCallback((fileList: File[]) => {
    setFileError(null);
    const toAdd: FileItem[] = [];
    for (const file of fileList) {
      if (!isAllowedFile(file)) {
        setFileError("Only PDF, DOCX, DOC, and TXT files are supported.");
        continue;
      }
      if (file.size > MAX_FILE_BYTES) {
        setFileError("File exceeds 10MB limit.");
        continue;
      }
      const id = crypto.randomUUID();
      toAdd.push({
        id,
        name: file.name,
        size: formatFileSize(file.size),
        progress: 0,
        file,
      });
    }
    if (toAdd.length > 0) {
      setFiles((prev) => [...prev, ...toAdd]);
      toAdd.forEach((item) => runMockUploadProgress(item.id, setFiles));
    }
  }, []);

  const handleDragEnter = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(true);
  };

  const handleDragLeave = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (!e.currentTarget.contains(e.relatedTarget as Node)) {
      setIsDragging(false);
    }
  };

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      e.stopPropagation();
      setIsDragging(false);
      const items = Array.from(e.dataTransfer.files);
      addValidFiles(items);
    },
    [addValidFiles]
  );

  const handleDragOver = (e: React.DragEvent) => e.preventDefault();

  const handleFileInput = (e: React.ChangeEvent<HTMLInputElement>) => {
    const items = Array.from(e.target.files ?? []);
    addValidFiles(items);
    e.target.value = "";
  };

  const removeFile = (id: string) => {
    setFiles((prev) => prev.filter((f) => f.id !== id));
    setFileError(null);
  };

  const canSubmit = urls.length > 0 || files.length > 0;

  const resetState = useCallback(() => {
    setUrlInput("");
    setUrlError(null);
    setUrls([]);
    setFiles([]);
    setFileError(null);
  }, []);

  const onInject = () => {
    if (!canSubmit) return;
    onSubmit?.({ urls, files: files.map((f) => f.file) });
    onOpenChange(false);
    resetState();
  };

  const onClose = (next: boolean) => {
    if (!next) resetState();
    onOpenChange(next);
  };

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent className="sm:max-w-2xl bg-gray-900 border-gray-700 p-8">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2 text-xl font-bold uppercase tracking-wide text-white">
            <Database className="h-5 w-5 text-cyan-400 shrink-0" />
            INJECT DATA SOURCE
          </DialogTitle>
        </DialogHeader>
        <div className="space-y-6 py-2">
          <div>
            <p className="text-xs uppercase tracking-wider text-gray-500 mb-2">
              01. CRAWL URL SOURCES
            </p>
            <div className="flex gap-3">
              <Input
                placeholder="https://docs.example.com/api"
                value={urlInput}
                onChange={(e) => {
                  setUrlInput(e.target.value);
                  setUrlError(null);
                }}
                onKeyDown={(e) => e.key === "Enter" && (e.preventDefault(), addUrl())}
                className="flex-1 font-mono text-sm"
                aria-invalid={!!urlError}
              />
              <Button
                type="button"
                onClick={addUrl}
                disabled={!urlInput.trim() || !isValidUrl(urlInput)}
                className="shrink-0 text-sm font-medium uppercase bg-cyan-500 hover:bg-cyan-600"
              >
                ADD
              </Button>
            </div>
            {urlError && (
              <p className="mt-1.5 text-xs text-destructive" role="alert">
                {urlError}
              </p>
            )}
            <ul className="mt-3 space-y-2">
              {urls.map((u, i) => (
                <li
                  key={`${u}-${i}`}
                  className="flex items-center gap-2 rounded-md bg-gray-800/50 px-3 py-2 text-sm group"
                >
                  <span className="text-cyan-400 shrink-0">Link</span>
                  <span className="font-mono text-xs text-gray-300 truncate flex-1 min-w-0">{u}</span>
                  <button
                    type="button"
                    onClick={() => removeUrl(i)}
                    className="shrink-0 p-1 rounded text-gray-400 hover:text-destructive hover:bg-gray-700/50 opacity-0 group-hover:opacity-100 transition-opacity"
                    aria-label={`Remove ${u}`}
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </li>
              ))}
            </ul>
          </div>
          <div>
            <div className="flex items-center justify-between gap-2 mb-2">
              <p className="text-xs uppercase tracking-wider text-gray-500">
                02. UPLOAD KNOWLEDGE FILES
              </p>
              <p className="text-xs text-gray-500">PDF, DOCX, TXT (Max 10MB)</p>
            </div>
            <div
              onDragEnter={handleDragEnter}
              onDragLeave={handleDragLeave}
              onDrop={handleDrop}
              onDragOver={handleDragOver}
              className={`min-h-[200px] rounded-lg border-2 border-dashed flex flex-col items-center justify-center gap-1 p-8 text-center cursor-pointer transition-colors ${
                isDragging
                  ? "border-cyan-500 bg-cyan-500/10 text-cyan-400"
                  : "border-gray-700 hover:border-cyan-500 text-gray-400 hover:text-gray-300"
              }`}
              onClick={() => fileInputRef.current?.click()}
            >
              <input
                ref={fileInputRef}
                id="inject-file-input"
                type="file"
                multiple
                accept=".pdf,.doc,.docx,.txt"
                className="hidden"
                onChange={handleFileInput}
              />
              <span className="text-sm">Drag and drop files here</span>
              <span className={`text-xs ${isDragging ? "text-cyan-400/80" : "text-gray-500"}`}>
                or click to browse local storage
              </span>
            </div>
            {fileError && (
              <p className="mt-1.5 text-xs text-destructive" role="alert">
                {fileError}
              </p>
            )}
            {files.length > 0 && (
              <ul className="mt-3 space-y-3">
                {files.map((f) => (
                  <li
                    key={f.id}
                    className="flex flex-col gap-1.5 rounded-md bg-gray-800/50 px-3 py-2 group"
                  >
                    <div className="flex items-center gap-2 min-w-0">
                      <span className="font-mono text-xs text-gray-300 truncate flex-1">
                        {f.name}
                      </span>
                      <button
                        type="button"
                        onClick={() => removeFile(f.id)}
                        className="shrink-0 p-1 rounded text-gray-400 hover:text-destructive hover:bg-gray-700/50 opacity-0 group-hover:opacity-100 transition-opacity"
                        aria-label={`Remove ${f.name}`}
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                    <p className="text-xs text-gray-500">{f.size}</p>
                    <Progress
                      value={f.progress}
                      className="h-2 w-full [&_[data-slot=progress-indicator]]:bg-cyan-500"
                    />
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
        <footer className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 pt-2 border-t border-gray-700">
          <div className="flex items-center gap-2 text-xs uppercase text-gray-500">
            <Info className="h-4 w-4 shrink-0 text-cyan-400" />
            <span>DATA WILL BE TOKENIZED AND STORED IN THE VECTOR DATABASE.</span>
          </div>
          <DialogFooter className="gap-3 sm:flex-row sm:justify-end">
            <Button
              variant="outline"
              onClick={() => onClose(false)}
              className="text-sm font-medium uppercase"
            >
              CANCEL
            </Button>
            <Button
              onClick={onInject}
              disabled={!canSubmit}
              className="text-sm font-medium uppercase bg-cyan-500 hover:bg-cyan-600"
              aria-label={canSubmit ? "Inject data" : "Add at least one URL or file to inject"}
            >
              INJECT DATA
            </Button>
          </DialogFooter>
        </footer>
      </DialogContent>
    </Dialog>
  );
}
