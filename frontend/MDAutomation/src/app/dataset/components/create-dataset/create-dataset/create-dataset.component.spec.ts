import { Router } from '@angular/router';

import { CreateDatasetComponent } from './create-dataset.component';

describe('CreateDatasetComponent', () => {
  it('navigates to dataset home when Cancel is clicked', () => {
    const routerSpy = jasmine.createSpyObj<Router>('Router', ['navigate']);
    const component = new CreateDatasetComponent({} as any, {} as any, routerSpy);

    component.onCancel();

    expect(routerSpy.navigate).toHaveBeenCalledWith(['/home/dataset']);
  });
});

