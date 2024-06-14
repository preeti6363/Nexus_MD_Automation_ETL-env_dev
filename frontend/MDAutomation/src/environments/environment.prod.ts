export const environment = {
  production: true,
  apiUrl: 'http://azw-nxautomwin.np-cloud-pg.com:8082/',
  redirectUrl: 'https://fedauth.pg.com/idp/startSSO.ping?PartnerSpId=FPDLA-MDPS',
  logoutUrl: 'https://fedauth.pg.com/idp/startSLO.ping?TargetResource=https://fedauth.pg.com/ext/logout',
  //logoutUrl: 'http://azw-nxautomwin.np-cloud-pg.com:4200'
  skipSSO: false,
  fpctemplate: 'MDAutomationCopyFPCTemplate_v003.xlsx',
  materialtemplate: 'MDAUseCase2CopyMaterialTemplate_v002.xlsx'
};
