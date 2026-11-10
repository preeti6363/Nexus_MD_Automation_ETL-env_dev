# MDAutomation

This project was generated with [Angular CLI](https://github.com/angular/angular-cli) version 11.0.4.

## Development server

Run `ng serve` for a dev server. Navigate to `http://localhost:4200/`. The app will automatically reload if you change any of the source files.

## Code scaffolding

Run `ng generate component component-name` to generate a new component. You can also use `ng generate directive|pipe|service|class|guard|interface|enum|module`.

## Build

Run `ng build` to build the project. The build artifacts will be stored in the `dist/` directory. Use the `--prod` flag for a production build.

### Copy from Enovia shortcut flag

`enableEnoviaSkipToTransformation` defaults to `false` in all
[environment configurations](src/environments). This hides the entire Sampling
Plan Check panel, including specification availability and the Skip to
Transformation button. The normal Next/manual-selection flow is unchanged.

To show the panel, set the flag to `true` in the environment file used by the
selected Angular build configuration and rebuild/redeploy the frontend. The panel
still requires sampling plan details, and the shortcut retains its existing
eligibility checks. This is a UI feature flag, not backend access control.

## Running unit tests

Run `ng test` to execute the unit tests via [Karma](https://karma-runner.github.io).

## Running end-to-end tests

Run `ng e2e` to execute the end-to-end tests via [Protractor](http://www.protractortest.org/).

## Further help

To get more help on the Angular CLI use `ng help` or go check out the [Angular CLI Overview and Command Reference](https://angular.io/cli) page.
