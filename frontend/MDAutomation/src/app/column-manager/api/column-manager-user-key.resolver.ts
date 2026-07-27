import { Inject, Injectable, Injector, Optional } from '@angular/core';
import { SESSION_STORAGE, StorageService } from 'ngx-webstorage-service';

import { ProductService } from '../../services/product.service';

export const COLUMN_MANAGER_USER_HEADER = 'X-MDAuto-User';

export class ColumnManagerUserKeyMissingError extends Error {
  constructor() {
    super('Column Manager user key is unavailable.');
    this.name = 'ColumnManagerUserKeyMissingError';
  }
}

@Injectable({
  providedIn: 'root'
})
export class ColumnManagerUserKeyResolver {
  constructor(
    private readonly injector: Injector,
    @Optional() @Inject(SESSION_STORAGE) private readonly storage: StorageService | null
  ) {}

  resolveUserKey(): string | null {
    const productServiceUserKey = this.normalizeUserKey(this.getProductServiceUsername());

    if (productServiceUserKey) {
      return productServiceUserKey;
    }

    return this.normalizeUserKey(this.getStoredUserId());
  }

  private getProductServiceUsername(): unknown {
    try {
      return this.injector.get(ProductService, null)?.username;
    } catch {
      return null;
    }
  }

  private getStoredUserId(): unknown {
    const injectedStorageUserId = this.storage?.get('userid');

    if (this.normalizeUserKey(injectedStorageUserId)) {
      return injectedStorageUserId;
    }

    try {
      return window.sessionStorage?.getItem('userid') || window.localStorage?.getItem('userid');
    } catch {
      return null;
    }
  }

  private normalizeUserKey(value: unknown): string | null {
    if (typeof value !== 'string') {
      return null;
    }

    const normalizedValue = value.trim();

    return normalizedValue || null;
  }
}
