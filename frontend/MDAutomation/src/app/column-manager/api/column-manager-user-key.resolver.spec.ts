import { TestBed } from '@angular/core/testing';
import { SESSION_STORAGE } from 'ngx-webstorage-service';

import { ProductService } from '../../services/product.service';
import { ColumnManagerUserKeyResolver } from './column-manager-user-key.resolver';

describe('ColumnManagerUserKeyResolver', () => {
  afterEach(() => {
    window.sessionStorage.removeItem('userid');
    TestBed.resetTestingModule();
  });

  it('returns trimmed ProductService username before storage fallback', () => {
    const storage = createStorage('storage.user');
    const resolver = configureResolver('  product.user  ', storage);

    expect(resolver.resolveUserKey()).toBe('product.user');
    expect(storage.get).not.toHaveBeenCalled();
  });

  it('falls back to trimmed userid from storage', () => {
    const storage = createStorage('  storage.user  ');
    const resolver = configureResolver('   ', storage);

    expect(resolver.resolveUserKey()).toBe('storage.user');
    expect(storage.get).toHaveBeenCalledOnceWith('userid');
  });

  it('returns null when no non-empty user key is available', () => {
    const storage = createStorage('   ');
    const resolver = configureResolver(null, storage);

    expect(resolver.resolveUserKey()).toBeNull();
  });

  it('falls back to browser sessionStorage when SESSION_STORAGE provider is unavailable', () => {
    window.sessionStorage.setItem('userid', '  browser.user  ');

    TestBed.configureTestingModule({
      providers: [
        ColumnManagerUserKeyResolver,
        {
          provide: ProductService,
          useValue: { username: null }
        }
      ]
    });

    expect(TestBed.inject(ColumnManagerUserKeyResolver).resolveUserKey()).toBe('browser.user');
  });

  function configureResolver(username: unknown, storage: { get: jasmine.Spy }): ColumnManagerUserKeyResolver {
    TestBed.configureTestingModule({
      providers: [
        ColumnManagerUserKeyResolver,
        {
          provide: ProductService,
          useValue: { username }
        },
        {
          provide: SESSION_STORAGE,
          useValue: storage
        }
      ]
    });

    return TestBed.inject(ColumnManagerUserKeyResolver);
  }

  function createStorage(userId: unknown): { get: jasmine.Spy } {
    return {
      get: jasmine.createSpy('get').and.returnValue(userId)
    };
  }
});
