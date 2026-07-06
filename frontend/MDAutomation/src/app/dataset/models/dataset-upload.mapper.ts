import { UploadDatasetModel } from './dataset-upload.model';

export function toUploadDatasetFormData(model: UploadDatasetModel): FormData {
  if (!model.title?.trim()) {
    throw new Error('Title is required');
  }

  if (!model.site?.trim()) {
    throw new Error('Site is required');
  }

  if (!(model.file instanceof File)) {
    throw new Error('File is required');
  }

  if (!model.userId?.trim()) {
    throw new Error('User ID is required');
  }

  const formData = new FormData();
  formData.append('title', model.title.trim());
  formData.append('site', model.site.trim());
  formData.append('file', model.file);
  formData.append('user_id', model.userId.trim());

  return formData;
}

