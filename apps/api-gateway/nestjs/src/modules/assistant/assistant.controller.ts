import { Body, Controller, Get, Post, UseGuards } from '@nestjs/common';
import { ApiOperation, ApiTags } from '@nestjs/swagger';
import { ThrottlerGuard } from '@nestjs/throttler';
import { AssistantService } from './assistant.service';
import { AskAssistantDto } from './dto/ask-assistant.dto';

@ApiTags('Assistant')
@Controller('assistant')
@UseGuards(ThrottlerGuard)
export class AssistantController {
  constructor(private readonly assistant: AssistantService) {}

  @Get('context')
  @ApiOperation({ summary: 'List the public sources the grounded analyst can cite' })
  context() {
    const grounding = this.assistant.grounding();
    return {
      leagues: grounding.leagues.map((l) => ({ code: l.code, name: l.name, data_through: l.data_through })),
      catalogue: grounding.catalogue
        ? { total: grounding.catalogue.total, aggregate: grounding.catalogue.aggregate }
        : null,
      statsbomb_backtest: Boolean(grounding.statsbomb_backtest),
      multiseason: Boolean(grounding.multiseason),
      model: Boolean(process.env.OPENAI_API_KEY || process.env.ASSISTANT_API_KEY),
    };
  }

  @Post('ask')
  @ApiOperation({
    summary: 'Answer from backtests, StatsBomb catalogue summaries, and optional tags',
    description:
      'Uses a template when no LLM key is set. With OPENAI_API_KEY, the model must cite only numbers present in the context; otherwise the template is returned.',
  })
  ask(@Body() dto: AskAssistantDto) {
    return this.assistant.ask(dto.question, dto.tags, dto.match);
  }
}
