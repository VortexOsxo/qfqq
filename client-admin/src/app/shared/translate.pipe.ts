import { Pipe, PipeTransform } from '@angular/core';
import { TranslationService } from '../core/services/translation.service';

@Pipe({ name: 't', standalone: true, pure: false })
export class TranslatePipe implements PipeTransform {
  constructor(private readonly translation: TranslationService) {}

  transform(value: string | null | undefined): string {
    return this.translation.t(value ?? '');
  }
}
