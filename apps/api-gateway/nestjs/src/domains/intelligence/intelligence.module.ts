import { Module } from '@nestjs/common';
import { DNAModule } from '../../modules/dna/dna.module';
import { SimulatorModule } from '../../modules/simulator/simulator.module';
import { ArchiveModule } from '../../modules/archive/archive.module';
import { PredictionsModule } from '../../modules/predictions/predictions.module';
import { MlProxyModule } from '../../modules/ml-proxy/ml-proxy.module';

@Module({
  imports: [DNAModule, SimulatorModule, ArchiveModule, PredictionsModule, MlProxyModule],
  exports: [DNAModule, SimulatorModule, ArchiveModule, PredictionsModule, MlProxyModule],
})
export class IntelligenceModule {}
