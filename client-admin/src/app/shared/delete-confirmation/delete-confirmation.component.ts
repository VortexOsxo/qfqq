import { AfterViewInit, Component, ElementRef, EventEmitter, Input, OnDestroy, Output, ViewChild } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { TranslatePipe } from '../translate.pipe';

@Component({
  selector: 'app-delete-confirmation',
  imports: [FormsModule, TranslatePipe],
  templateUrl: './delete-confirmation.component.html',
  styleUrl: './delete-confirmation.component.scss',
})
export class DeleteConfirmationComponent implements AfterViewInit, OnDestroy {
  @Input({ required: true }) title = '';
  @Input({ required: true }) description = '';
  @Input({ required: true }) identity = '';
  @Input({ required: true }) inputLabel = '';
  @Input({ required: true }) expectedValue = '';
  @Input() busy = false;
  @Input() disabled = false;
  @Input() error = '';
  @Output() readonly confirmDeletion = new EventEmitter<string>();
  @Output() readonly cancelDeletion = new EventEmitter<void>();
  @ViewChild('dialog') private dialog!: ElementRef<HTMLDialogElement>;

  enteredValue = '';

  ngAfterViewInit(): void {
    this.dialog.nativeElement.showModal();
  }

  ngOnDestroy(): void {
    if (this.dialog.nativeElement.open) this.dialog.nativeElement.close();
  }

  cancel(event?: Event): void {
    event?.preventDefault();
    if (!this.busy) this.cancelDeletion.emit();
  }

  confirm(): void {
    if (!this.busy && !this.disabled && this.expectedValue !== '' && this.enteredValue === this.expectedValue) {
      this.confirmDeletion.emit(this.enteredValue);
    }
  }
}
