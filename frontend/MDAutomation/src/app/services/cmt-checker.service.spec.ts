import { TestBed } from '@angular/core/testing';

import { CmtCheckerService } from './cmt-checker.service';

describe('CmtCheckerService', () => {
  let service: CmtCheckerService;

  beforeEach(() => {
    TestBed.configureTestingModule({});
    service = TestBed.inject(CmtCheckerService);
  });

  it('should be created', () => {
    expect(service).toBeTruthy();
  });
});
