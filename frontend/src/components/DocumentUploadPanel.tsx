import { useCallback, useState } from 'react';
import { useDropzone } from 'react-dropzone';
import { useQueryClient } from '@tanstack/react-query';
import { documentsApi } from '../services/api';
import { queryKeys } from '../services/queryKeys';

interface UploadProgress {
  file: File;
  progress: number;
  status: 'uploading' | 'done' | 'error';
  error?: string;
}

export default function DocumentUploadPanel() {
  const queryClient = useQueryClient();
  const [uploads, setUploads] = useState<UploadProgress[]>([]);

  const onDrop = useCallback(
    async (acceptedFiles: File[]) => {
      const newUploads: UploadProgress[] = acceptedFiles.map((file) => ({
        file,
        progress: 0,
        status: 'uploading',
      }));
      setUploads((prev) => [...prev, ...newUploads]);

      for (const file of acceptedFiles) {
        try {
          setUploads((prev) =>
            prev.map((u) => (u.file === file ? { ...u, progress: 50 } : u))
          );
          await documentsApi.upload(file);
          setUploads((prev) =>
            prev.map((u) =>
              u.file === file ? { ...u, progress: 100, status: 'done' } : u
            )
          );
          queryClient.invalidateQueries({ queryKey: queryKeys.documents.all });
        } catch (err: unknown) {
          const message =
            err instanceof Error ? err.message : (err as { message?: string })?.message ?? 'Upload failed';
          setUploads((prev) =>
            prev.map((u) =>
              u.file === file ? { ...u, status: 'error', error: message } : u
            )
          );
        }
      }
    },
    [queryClient]
  );

  const { getRootProps, getInputProps, isDragActive, fileRejections } = useDropzone({
    onDrop,
    accept: {
      'application/pdf': ['.pdf'],
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
      'text/plain': ['.txt'],
      'text/markdown': ['.md'],
      'application/vnd.openxmlformats-officedocument.presentationml.presentation': ['.pptx'],
      'text/csv': ['.csv'],
      'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': ['.xlsx'],
    },
    maxSize: 50 * 1024 * 1024, // 50 MB
  });

  return (
    <div className="space-y-4">
      {/* Drop zone */}
      <div
        {...getRootProps()}
        className={`border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-colors ${
          isDragActive
            ? 'border-primary-500 bg-primary-500/10'
            : 'border-gray-700 hover:border-gray-500 bg-gray-900'
        }`}
      >
        <input {...getInputProps()} />
        <div className="text-4xl mb-3">📄</div>
        {isDragActive ? (
          <p className="text-primary-400">Drop files here…</p>
        ) : (
          <>
            <p className="text-gray-300 font-medium">Drag &amp; drop files here</p>
            <p className="text-gray-500 text-sm mt-1">or click to browse</p>
            <p className="text-gray-600 text-xs mt-2">
              PDF, DOCX, TXT, MD, PPTX, CSV, XLSX · Max 50 MB
            </p>
          </>
        )}
      </div>

      {/* Validation errors for rejected files */}
      {fileRejections.length > 0 && (
        <div className="space-y-1">
          {fileRejections.map(({ file, errors }) => (
            <div key={file.name} className="bg-red-900/20 border border-red-800 rounded-lg px-3 py-2">
              <span className="text-red-400 text-xs font-medium">{file.name}</span>
              {errors.map((e) => (
                <p key={e.code} className="text-red-500 text-xs mt-0.5">
                  {e.message}
                </p>
              ))}
            </div>
          ))}
        </div>
      )}

      {/* Upload progress list */}
      {uploads.length > 0 && (
        <div className="space-y-2">
          {uploads.map((upload, i) => (
            <div
              key={i}
              className="bg-gray-900 rounded-lg p-3 border border-gray-800"
            >
              <div className="flex items-center justify-between mb-1">
                <span className="text-sm text-gray-300 truncate max-w-xs">
                  {upload.file.name}
                </span>
                <span
                  className={`text-xs px-2 py-0.5 rounded-full ${
                    upload.status === 'done'
                      ? 'bg-green-900 text-green-400'
                      : upload.status === 'error'
                      ? 'bg-red-900 text-red-400'
                      : 'bg-blue-900 text-blue-400'
                  }`}
                >
                  {upload.status === 'done'
                    ? '✓ Uploaded'
                    : upload.status === 'error'
                    ? '✗ Failed'
                    : 'Uploading…'}
                </span>
              </div>

              {upload.status === 'uploading' && (
                <div className="w-full bg-gray-800 rounded-full h-1.5">
                  <div
                    className="bg-primary-500 h-1.5 rounded-full transition-all"
                    style={{ width: `${upload.progress}%` }}
                  />
                </div>
              )}

              {upload.error && (
                <p className="text-red-400 text-xs mt-1">{upload.error}</p>
              )}
            </div>
          ))}
          <button
            onClick={() => setUploads([])}
            className="text-xs text-gray-500 hover:text-gray-300 transition-colors"
          >
            Clear
          </button>
        </div>
      )}
    </div>
  );
}
