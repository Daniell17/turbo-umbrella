import { Module } from '@nestjs/common';
import { HttpModule } from '@nestjs/axios';
import { PythonApiService } from './python-api.service';

@Module({
  imports: [
    HttpModule.registerAsync({
      useFactory: () => ({
        timeout: 30000,
        maxRedirects: 5,
        headers: {
          'Content-Type': 'application/json',
        },
      }),
    }),
  ],
  providers: [PythonApiService],
  exports: [PythonApiService],
})
export class PythonApiModule {}
