import { HttpErrorResponse } from '@angular/common/http';
import { FormBuilder } from '@angular/forms';
import { Router } from '@angular/router';
import { StorageService } from 'ngx-webstorage-service';
import { throwError } from 'rxjs';

import { ProductSelectComponent } from './product-select.component';
import { ProductService } from '../services/product.service';
import { AuditTrailService } from '../services/audit-trail.service';

describe('ProductSelectComponent', () => {
  let component: ProductSelectComponent;
  let productService: jasmine.SpyObj<ProductService>;
  let router: jasmine.SpyObj<Router>;
  let auditTrailService: jasmine.SpyObj<AuditTrailService>;

  beforeEach(() => {
    productService = jasmine.createSpyObj('ProductService', ['postProd', 'setProductFrame']);
    productService.username = 'test-user';
    router = jasmine.createSpyObj('Router', ['navigate']);
    auditTrailService = jasmine.createSpyObj('AuditTrailService', ['clearStorageKey', 'storeOnLocalStorage']);
    const storage = jasmine.createSpyObj<StorageService>('StorageService', ['remove']);
    component = new ProductSelectComponent(router, productService, new FormBuilder(), storage, auditTrailService);
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });

  it('displays the backend site permission message for HTTP 403', () => {
    const permissionError = 'User does not have access to site(s): C104r';
    productService.postProd.and.returnValue(throwError(new HttpErrorResponse({
      status: 403,
      error: { permissionError }
    })));

    component.onSubmit();

    expect(component.errorDefault).toBe(permissionError);
    expect(component.loading).toBeFalse();
    expect(component.ProductDetails.enabled).toBeTrue();
    expect(router.navigate).not.toHaveBeenCalled();
    expect(productService.setProductFrame).not.toHaveBeenCalled();
    expect(auditTrailService.storeOnLocalStorage).not.toHaveBeenCalled();
  });

  it('retains the existing fallback when the backend has no permission message', () => {
    productService.postProd.and.returnValue(throwError(new HttpErrorResponse({
      status: 400,
      error: { error: 'Product lookup failed' }
    })));

    component.onSubmit();

    expect(component.errorDefault).toBe('Finished Product not found for this site');
    expect(component.loading).toBeFalse();
    expect(component.ProductDetails.enabled).toBeTrue();
  });
});
