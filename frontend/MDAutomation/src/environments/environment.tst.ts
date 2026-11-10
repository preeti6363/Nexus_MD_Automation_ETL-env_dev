// This file can be replaced during build by using the `fileReplacements` array.
// `ng build --prod` replaces `environment.ts` with `environment.prod.ts`.
// The list of file replacements can be found in `angular.json`.

export const environment = {
  production: false,
  apiUrl: 'https://azw-nxautomwt01.int.pg.com:8082/',
  redirectUrl: 'https://fedauthtst.pg.com/idp/startSSO.ping?PartnerSpId=FPDLA-TEST',
  logoutUrl: 'https://fedauthtst.pg.com/idp/startSLO.ping?TargetResource=https://fedauthtst.pg.com/ext/logout',
  skipSSO: false,
  enableEnoviaSkipToTransformation: false,
  fpctemplate: 'MD Automation CopyFPC Template_v005.xlsx',
  materialtemplate: 'MD Automation CopyMaterial Template_v004.xlsx',
  supporturl: 'https://pgglobalenterprise.service-now.com/itsm?id=itsm_sc_cat_item&sys_id=f727b6e0db1860d860dda4ecd3961986',
  mockData: false
};

/*
 * For easier debugging in development mode, you can import the following file
 * to ignore zone related error stack frames such as `zone.run`, `zoneDelegate.invokeTask`.
 *
 * This import should be commented out in production mode because it will have a negative impact
 * on performance if an error is thrown.
 */
// import 'zone.js/dist/zone-error';  // Included with Angular CLI.
