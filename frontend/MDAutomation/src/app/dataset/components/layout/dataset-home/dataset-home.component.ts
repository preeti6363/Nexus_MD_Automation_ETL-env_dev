import { CommonModule, NgOptimizedImage } from '@angular/common';
import { Component } from '@angular/core';
import { Router } from '@angular/router';
import { Button } from 'primeng/button';
import { TooltipModule } from 'primeng/tooltip';

import { DatasetContainerComponent } from '../dataset-container/dataset-container.component';

interface DatasetHomeAction {
  readonly label: string;
  readonly hint: string;
  readonly icon: string;
  readonly route: string;
}

@Component({
  selector: 'app-dataset-home',
  standalone: true,
  imports: [CommonModule, NgOptimizedImage, DatasetContainerComponent, Button, TooltipModule],
  templateUrl: './dataset-home.component.html',
  styleUrls: ['./dataset-home.component.scss']
})
export class DatasetHomeComponent {
  readonly actions: readonly DatasetHomeAction[] = [
    {
      label: 'Upload Template',
      hint: 'Use a template to create multiple batches and samples.',
      icon: 'pi pi-upload',
      route: '/home/dataset/upload'
    },
    {
      label: 'Single Item',
      hint: 'Create one batch and sample record manually.',
      icon: 'pi pi-plus',
      route: '/home/dataset/create'
    },
    {
      label: 'Recent Runs',
      hint: 'View previously submitted batch and sample runs.',
      icon: 'pi pi-clock',
      route: '/home/dataset/recent-runs'
    }
  ];

  constructor(private readonly router: Router) {}

  navigateTo(route: string): void {
    this.router.navigateByUrl(route);
  }
}


