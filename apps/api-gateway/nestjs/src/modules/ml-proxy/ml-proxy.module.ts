import { Module } from '@nestjs/common';
import { MlProxyService } from './ml-proxy.service';

@Module({
  providers: [MlProxyService],
  exports: [MlProxyService],
})
export class MlProxyModule {}
