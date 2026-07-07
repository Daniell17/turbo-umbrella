import { ApiProperty } from '@nestjs/swagger';
import { IsIn } from 'class-validator';
import { SHORTLIST_ITEM_STATUSES } from '../recruitment.service';

export class UpdateShortlistItemStatusDto {
  @ApiProperty({
    description: 'Pipeline status',
    enum: SHORTLIST_ITEM_STATUSES,
  })
  @IsIn([...SHORTLIST_ITEM_STATUSES])
  status: (typeof SHORTLIST_ITEM_STATUSES)[number];
}
