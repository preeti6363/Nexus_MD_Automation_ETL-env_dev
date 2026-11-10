export const environment = {
  production: true,
  apiUrl: 'https://azw-nxautomwin.int.pg.com:8082/',
  redirectUrl: 'https://fedauth.pg.com/idp/startSSO.ping?PartnerSpId=FPDLA-MDPS',
  logoutUrl: 'https://fedauth.pg.com/idp/startSLO.ping?TargetResource=https://fedauth.pg.com/ext/logout',
  //logoutUrl: 'http://azw-nxautomwin.np-cloud-pg.com:4200'
  skipSSO: false,
  enableEnoviaSkipToTransformation: false,
  fpctemplate: 'MD Automation CopyFPC Template_v005.xlsx',
  materialtemplate: 'MD Automation CopyMaterial Template_v005.xlsx',
  supporturl: 'https://pgglobalenterprise.service-now.com/itsm?id=itsm_sc_cat_item&sys_id=f3f2d1eadb0c2f40ff41fb451d96197e',
  mockData: false
};
