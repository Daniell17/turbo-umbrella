import { Global, Module } from '@nestjs/common';
import { ConfigModule } from '@nestjs/config';
import { QStashService } from './qstash.service';
import { QStashSignatureGuard } from './qstash-signature.guard';
import { QStashBootstrapService } from './qstash-bootstrap.service';

@Global()
@Module({
  imports: [ConfigModule],
  providers: [QStashService, QStashSignatureGuard, QStashBootstrapService],
  exports: [QStashService, QStashSignatureGuard],
})
export class QStashModule {}
