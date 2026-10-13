export interface SpecificationSelection {
  readonly specificationId: string;
  readonly specificationVersion: string;
  readonly specVersionStatus: string | null;
}

export interface SpecificationSelectionsState {
  readonly specifications: readonly SpecificationSelection[];
  readonly title: string;
}

export function specificationSelectionKey(
  identity: { specificationId: string; specificationVersion: string }
): string {
  return JSON.stringify([identity.specificationId, identity.specificationVersion]);
}
