import { Module, Global } from '@nestjs/common';
import { HttpModule } from '@nestjs/axios';
import { PythonClientService } from './python-client.service';

@Global()
@Module({
  imports: [
    HttpModule.register({
      timeout: 30000,
      maxRedirects: 5,
    }),
  ],
  providers: [PythonClientService],
  exports: [PythonClientService],
})
export class PythonClientModule {}
