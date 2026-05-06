import { toUploadDatasetFormData } from './dataset-upload.mapper';
import { UploadDatasetModel } from './dataset-upload.model';

describe('dataset-upload.mapper', () => {
  const file = new File(['id,name\n1,test'], 'dataset.csv', { type: 'text/csv' });

  it('maps upload model to FormData', () => {
    const model: UploadDatasetModel = {
      title: '  Upload title  ',
      site: '  B680  ',
      file
    };

    const formData = toUploadDatasetFormData(model);

    expect(formData.get('title')).toBe('Upload title');
    expect(formData.get('site')).toBe('B680');
    expect(formData.get('file')).toBe(file);
  });

  it('throws when title is missing', () => {
    const model = {
      title: '   ',
      site: 'B680',
      file
    } as UploadDatasetModel;

    expect(() => toUploadDatasetFormData(model)).toThrowError('Title is required');
  });

  it('throws when site is missing', () => {
    const model = {
      title: 'Upload title',
      site: '',
      file
    } as UploadDatasetModel;

    expect(() => toUploadDatasetFormData(model)).toThrowError('Site is required');
  });

  it('throws when file is missing', () => {
    const model = {
      title: 'Upload title',
      site: 'B680',
      file: null
    } as unknown as UploadDatasetModel;

    expect(() => toUploadDatasetFormData(model)).toThrowError('File is required');
  });
});

