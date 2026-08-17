import { Component, Input } from '@angular/core';
import { CommonModule } from '@angular/common';
import { WorkItem } from '../../models/models';

@Component({
  selector: 'app-work-item-card',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './work-item-card.component.html',
  styleUrls: ['./work-item-card.component.css'],
})
export class WorkItemCardComponent {
  @Input() item!: WorkItem;
  expanded = false;

  toggleExpand(): void {
    if (this.item.children.length) {
      this.expanded = !this.expanded;
    }
  }

  get progressWidth(): string {
    return `${Math.min(this.item.percent_complete, 100)}%`;
  }
}
