import { z } from 'zod';

export const allowedResumeExtensions = ['.pdf', '.docx', '.txt'] as const;
export const maxResumeFileSizeBytes = 5 * 1024 * 1024;

export interface UploadFormInput {
  file: File | null;
  jobDescription: string;
}

export interface UploadFormErrors {
  file?: string;
  jobDescription?: string;
}

function getFileExtension(fileName: string): string {
  const dotIndex = fileName.lastIndexOf('.');
  return dotIndex >= 0 ? fileName.slice(dotIndex).toLowerCase() : '';
}

const uploadFormSchema = z.object({
  file: z
    .custom<File>((value) => value instanceof File, {
      message: 'Choose a resume file to analyze.',
    })
    .superRefine((file, context) => {
      const extension = getFileExtension(file.name);
      if (!allowedResumeExtensions.includes(extension as (typeof allowedResumeExtensions)[number])) {
        context.addIssue({
          code: z.ZodIssueCode.custom,
          message: 'Unsupported file type. Use PDF, DOCX, or TXT.',
        });
      }

      if (file.size > maxResumeFileSizeBytes) {
        context.addIssue({
          code: z.ZodIssueCode.custom,
          message: 'File is too large. Choose a file smaller than 5 MB.',
        });
      }
    }),
  jobDescription: z.string().trim().max(10000, 'Job description is too long.'),
});

export function validateUploadForm(input: UploadFormInput): UploadFormErrors {
  const result = uploadFormSchema.safeParse({
    file: input.file,
    jobDescription: input.jobDescription,
  });

  if (result.success) {
    return {};
  }

  const errors: UploadFormErrors = {};
  for (const issue of result.error.issues) {
    const field = issue.path[0];
    if (field === 'file' && !errors.file) {
      errors.file = issue.message;
    }
    if (field === 'jobDescription' && !errors.jobDescription) {
      errors.jobDescription = issue.message;
    }
  }

  return errors;
}
