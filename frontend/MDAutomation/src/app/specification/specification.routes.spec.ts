import { Component } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';

import { SpecificationDetailPageComponent } from './pages/specification-detail-page.component';
import { SpecificationSearchPageComponent } from './pages/specification-search-page.component';
import { SPECIFICATION_ROUTES, specificationWriteGuard } from './specification.routes';

@Component({ standalone: true, template: '' })
class WriteGuardTestComponent {
  pending = false;

  canLeave(): boolean {
    return !this.pending;
  }
}

describe('SPECIFICATION_ROUTES', () => {
  it('keeps a stable parameterized details route beside the search route', () => {
    const detailsRoute = SPECIFICATION_ROUTES.find((route) => route.path === 'details/:specificationId/:specificationVersion');
    const searchRoute = SPECIFICATION_ROUTES.find((route) => route.path === 'search');

    expect(detailsRoute?.component).toBe(SpecificationDetailPageComponent);
    expect(searchRoute?.component).toBe(SpecificationSearchPageComponent);
    expect(detailsRoute?.canDeactivate).toEqual([specificationWriteGuard]);
  });

  it('blocks both reused details-parameter navigation and departure until a write finishes', async () => {
    TestBed.configureTestingModule({
      providers: [provideRouter([
        { path: 'details/:id/:version', component: WriteGuardTestComponent, canDeactivate: [specificationWriteGuard] },
        { path: 'search', component: WriteGuardTestComponent }
      ])]
    });
    const harness = await RouterTestingHarness.create();
    const page = await harness.navigateByUrl('/details/SPEC-123/1', WriteGuardTestComponent);
    const router = TestBed.inject(Router);
    page.pending = true;
    expect(await router.navigateByUrl('/details/SPEC-123/2')).toBeFalse();
    expect(router.url).toBe('/details/SPEC-123/1');
    expect(await router.navigateByUrl('/search')).toBeFalse();
    expect(router.url).toBe('/details/SPEC-123/1');
    page.pending = false;
    expect(await router.navigateByUrl('/details/SPEC-123/2')).toBeTrue();
    expect(router.url).toBe('/details/SPEC-123/2');
    expect(await router.navigateByUrl('/search')).toBeTrue();
    expect(router.url).toBe('/search');
  });
});
